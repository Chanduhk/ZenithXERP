"""
ZenithX ERP — Inventory Service
"""

from datetime import date
from typing import Optional, List
import uuid
from app.repositories.inventory_repository import InventoryRepository
from app.models.inventory import InventoryItem, StockTransaction, TransactionType, Warehouse, VendorBill, VendorBillItem, VendorPayment, VendorReturn, VendorReturnItem
from app.core.exceptions import EntityNotFoundError, ValidationError
from app.services.notification_service import NotificationService

VALID_UOM = {"Nos", "Pcs", "Kg", "Gm", "Ltr", "Ml", "Mtr", "Cm", "Mm", "Ft", "Inch", "Sqft", "Sqm", "Rft", "Box", "Set", "Pair", "Roll", "Bundle", "Bag", "Ton", "Quintal"}
VALID_GST_RATES = {0, 0.1, 0.25, 3, 5, 12, 18, 28}


class InventoryService:
    """Service for managing core inventory operations."""

    def __init__(self, inventory_repo: InventoryRepository, notification_service: NotificationService | None = None):
        self._repo = inventory_repo
        self._notification_service = notification_service

    # ── Helpers ──────────────────────────────────────────────────────────

    def _get_or_create_item(self, company_id: str, warehouse_id: str, product_id: str) -> InventoryItem:
        item = self._repo.get_inventory_item(company_id, warehouse_id, product_id)
        if not item:
            item = InventoryItem(
                company_id=company_id,
                warehouse_id=warehouse_id,
                product_id=product_id,
                quantity_on_hand=0.0,
                quantity_reserved=0.0,
                reorder_level=0.0,
            )
            item = self._repo.create_inventory_item(item)
        return item
        
    def _check_low_stock(self, company_id: str, product: "Product", delta: float) -> None:
        if not self._notification_service or delta >= 0:
            return
            
        current = float(product.current_stock or 0)
        minimum = float(product.minimum_stock_level or 0)
        
        # If it was above minimum before this delta, and now is at or below
        prev_stock = current - delta
        
        if prev_stock > minimum and current <= minimum:
            self._notification_service.broadcast_event(
                company_id=company_id,
                event_type="low_stock",
                title="Low Stock Alert",
                message=f"Product '{product.name}' has dropped below minimum stock level ({minimum}). Current: {current}",
                severity="warning",
                entity_type="product",
                entity_id=product.id
            )

    # ── Invoice Stock Movements ──────────────────────────────────────────

    def record_invoice_movement(self, company_id: str, product_id: str, quantity: float, reference_id: str, resulting_stock: float) -> StockTransaction:
        """Persist the stock ledger movement created by an invoice save/edit/delete."""
        warehouse = self._repo.get_default_warehouse(company_id)
        if warehouse is None:
            warehouse = self._repo.create_warehouse(Warehouse(company_id=company_id, name="Main Warehouse", is_default=True))
        item = self._get_or_create_item(company_id, warehouse.id, product_id)
        item.quantity_on_hand = float(resulting_stock)
        txn = StockTransaction(
            company_id=company_id,
            inventory_item_id=item.id,
            transaction_type=TransactionType.OUT if quantity < 0 else TransactionType.IN,
            quantity=-abs(quantity) if quantity < 0 else abs(quantity),
            reference_id=reference_id,
            notes="Invoice inventory movement",
        )
        return self._repo.record_transaction_no_commit(txn)

    # ── Stock Operations ─────────────────────────────────────────────────

    def receive_stock(self, company_id: str, warehouse_id: str, product_id: str, quantity: float, reference_id: Optional[str] = None) -> StockTransaction:
        """Adds stock to a warehouse."""
        if quantity <= 0:
            raise ValidationError("Quantity to receive must be positive")

        item = self._get_or_create_item(company_id, warehouse_id, product_id)

        item.quantity_on_hand += quantity
        self._repo.adjust_product_stock(product_id, quantity)

        txn = StockTransaction(
            company_id=company_id,
            inventory_item_id=item.id,
            transaction_type=TransactionType.IN,
            quantity=quantity,
            reference_id=reference_id,
        )
        return self._repo.record_transaction(txn)

    def consume_stock(self, company_id: str, warehouse_id: str, product_id: str, quantity: float, reference_id: Optional[str] = None) -> StockTransaction:
        """Removes stock from a warehouse (e.g., used in a project)."""
        if quantity <= 0:
            raise ValidationError("Quantity to consume must be positive")

        item = self._get_or_create_item(company_id, warehouse_id, product_id)

        if item.quantity_on_hand < quantity:
            raise ValidationError(f"Insufficient stock for product {product_id}. Available: {item.quantity_on_hand}, Requested: {quantity}")

        item.quantity_on_hand -= quantity
        product = self._repo.adjust_product_stock(product_id, -quantity)
        self._check_low_stock(company_id, product, -quantity)

        txn = StockTransaction(
            company_id=company_id,
            inventory_item_id=item.id,
            transaction_type=TransactionType.OUT,
            quantity=-quantity,
            reference_id=reference_id,
        )
        return self._repo.record_transaction(txn)

    # ── Vendor Bill CRUD ─────────────────────────────────────────────────

    def _validate_vendor_bill_items(self, items_data: list[dict]) -> None:
        """Comprehensive validation for vendor bill line items."""
        if not items_data:
            raise ValidationError("At least one product is required on a vendor bill.")

        seen_product_ids: set[str] = set()
        for index, item_data in enumerate(items_data, start=1):
            product_id = item_data.get("product_id")
            if not product_id:
                raise ValidationError(f"Row {index}: Product is required.")

            if product_id in seen_product_ids:
                raise ValidationError(f"Row {index}: Duplicate product in the same bill. Each product should appear only once.")
            seen_product_ids.add(product_id)

            quantity = float(item_data.get("quantity") or 0)
            if quantity <= 0:
                raise ValidationError(f"Row {index}: Quantity must be greater than zero.")

            cost = float(item_data.get("purchase_cost") or item_data.get("unit_price") or item_data.get("rate") or 0)
            if cost < 0:
                raise ValidationError(f"Row {index}: Rate/Cost cannot be negative.")

            tax_rate = float(item_data.get("tax_rate") or 0)
            if tax_rate < 0 or tax_rate > 100:
                raise ValidationError(f"Row {index}: GST rate must be between 0 and 100.")

    def build_preview_vendor_bill(self, company_id: str, data: dict) -> VendorBill:
        """Calculate and return the vendor bill preview without saving it to the database."""
        vendor_id = data.get("vendor_id", "preview_vendor")
        bill_number = data.get("bill_number", "PREVIEW")
        items_data = data.get("items") or []
        
        if items_data:
            self._validate_vendor_bill_items(items_data)

        from datetime import datetime
        # Provide defaults for all required fields in the Pydantic schema
        bill = VendorBill(
            id="preview_id",
            company_id=company_id,
            vendor_id=vendor_id,
            bill_number=bill_number,
            bill_date=data.get("bill_date") or date.today(),
            due_date=data.get("due_date"),
            reference_number=data.get("reference_number"),
            supplier_gstin=data.get("supplier_gstin"),
            attachment_path=data.get("attachment_path"),
            notes=data.get("notes"),
            status="active",
            credit_amount=float(data.get("credit_amount") or 0.0),
            debit_amount=float(data.get("debit_amount") or 0.0),
            amount_paid=0.0,
            payment_status=data.get("payment_status", "unpaid"),
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        self._populate_vendor_bill_items(bill, items_data)
        
        # Manually attach fake item IDs and timestamps for Pydantic validation
        for idx, item in enumerate(bill.items):
            item.id = f"preview_item_{idx}"
            item.created_at = datetime.utcnow()
            item.updated_at = datetime.utcnow()
            
        return bill

    def create_vendor_bill(self, company_id: str, data: dict) -> VendorBill:
        vendor_id = data.get("vendor_id")
        bill_number = data.get("bill_number")
        if not vendor_id:
            raise ValidationError("Vendor is required for a vendor bill.")
        if not bill_number:
            raise ValidationError("Bill number is required.")
        items_data = data.get("items") or []
        self._validate_vendor_bill_items(items_data)

        import uuid
        bill = VendorBill(
            id=str(uuid.uuid4()),
            company_id=company_id,
            vendor_id=vendor_id,
            bill_number=bill_number,
            bill_date=data.get("bill_date") or date.today(),
            reference_number=data.get("reference_number"),
            supplier_gstin=data.get("supplier_gstin"),
            attachment_path=data.get("attachment_path"),
            notes=data.get("notes"),
            status="active",
            credit_amount=float(data.get("credit_amount") or 0.0),
            debit_amount=float(data.get("debit_amount") or 0.0),
            amount_paid=0.0,
            payment_status=data.get("payment_status", "unpaid")
        )
        self._populate_vendor_bill_items(bill, items_data)
        try:
            self._repo.flush_vendor_bill(bill)
            self._apply_vendor_bill_stock(bill, direction=1)
            self._repo.commit()
            return bill
        except Exception:
            self._repo.rollback()
            raise

    def update_vendor_bill(self, bill_id: str, data: dict) -> VendorBill:
        bill = self._repo.get_vendor_bill(bill_id)
        if not bill:
            raise EntityNotFoundError("VendorBill", bill_id)
        if bill.status == "cancelled":
            raise ValidationError("Cannot edit a cancelled vendor bill.")

        items_data = data.get("items") or []
        if "items" in data:
            self._validate_vendor_bill_items(items_data)

        try:
            # Reverse previous stock
            self._apply_vendor_bill_stock(bill, direction=-1)

            bill.vendor_id = data.get("vendor_id") or bill.vendor_id
            bill.bill_number = data.get("bill_number") or bill.bill_number
            bill.bill_date = data.get("bill_date") or bill.bill_date
            bill.reference_number = data.get("reference_number") if "reference_number" in data else bill.reference_number
            bill.supplier_gstin = data.get("supplier_gstin")
            bill.attachment_path = data.get("attachment_path")
            bill.notes = data.get("notes")
            if "credit_amount" in data:
                bill.credit_amount = float(data.get("credit_amount") or 0.0)
            if "debit_amount" in data:
                bill.debit_amount = float(data.get("debit_amount") or 0.0)

            if "items" in data:
                bill.items.clear()
                self._populate_vendor_bill_items(bill, items_data)
                
            if "payment_status" in data:
                bill.payment_status = data["payment_status"]

            self._repo.flush_vendor_bill(bill)
            # Apply new stock
            self._apply_vendor_bill_stock(bill, direction=1)
            self._repo.commit()
            return bill
        except Exception:
            self._repo.rollback()
            raise

    def delete_vendor_bill(self, bill_id: str) -> bool:
        bill = self._repo.get_vendor_bill(bill_id)
        if not bill:
            raise EntityNotFoundError("VendorBill", bill_id)
        try:
            # Reverse stock only for active bills
            if bill.status != "cancelled":
                self._apply_vendor_bill_stock(bill, direction=-1)
            bill.is_deleted = True
            for item in bill.items:
                item.is_deleted = True
            bill.bump_version()
            self._repo.commit()
            return True
        except Exception:
            self._repo.rollback()
            raise

    def cancel_vendor_bill(self, bill_id: str) -> VendorBill:
        """Cancel a vendor bill — reverse stock and mark as cancelled."""
        bill = self._repo.get_vendor_bill(bill_id)
        if not bill:
            raise EntityNotFoundError("VendorBill", bill_id)
        if bill.status == "cancelled":
            raise ValidationError("Bill is already cancelled.")
        try:
            self._apply_vendor_bill_stock(bill, direction=-1)
            bill.status = "cancelled"
            bill.bump_version()
            self._repo.commit()
            return bill
        except Exception:
            self._repo.rollback()
            raise

    def get_vendor_bill(self, bill_id: str) -> VendorBill:
        """Retrieve a single vendor bill for preview/edit."""
        bill = self._repo.get_vendor_bill(bill_id)
        if not bill:
            raise EntityNotFoundError("VendorBill", bill_id)
        return bill

    def get_vendor_bill_for_print(self, bill_id: str) -> VendorBill:
        """Retrieve a vendor bill with all relations for PDF generation."""
        bill = self._repo.get_vendor_bill_with_vendor(bill_id)
        if not bill:
            raise EntityNotFoundError("VendorBill", bill_id)
        return bill

    def get_vendor_bills(self, company_id: str, vendor_id: str | None = None) -> list[VendorBill]:
        return self._repo.get_vendor_bills(company_id, vendor_id)

    def search_vendor_bills(self, company_id: str, search_term: str = "") -> list[VendorBill]:
        return self._repo.search_vendor_bills(company_id, search_term)
    def get_payments_for_bill(self, bill_id: str) -> list[VendorPayment]:
        """Fetch all payments for a specific vendor bill."""
        bill = self._repo.get_vendor_bill(bill_id)
        if not bill:
            raise EntityNotFoundError("VendorBill", bill_id)
        # Using the active session, lazy loading should work or can query directly.
        # Ensure we return a list of payments
        return list(bill.payments)

    def record_vendor_payment(self, bill_id: str, data: dict) -> VendorPayment:
        """Record a payment for a vendor bill."""
        bill = self._repo.get_vendor_bill(bill_id)
        if not bill:
            raise EntityNotFoundError("VendorBill", bill_id)
        
        amount = float(data.get("amount") or 0)
        if amount <= 0:
            raise ValidationError("Payment amount must be greater than zero.")
        
        if amount > bill.balance_due:
            raise ValidationError(f"Payment amount ({amount}) cannot exceed balance due ({bill.balance_due}).")

        payment = VendorPayment(
            company_id=bill.company_id,
            vendor_id=bill.vendor_id,
            vendor_bill_id=bill.id,
            payment_date=data.get("payment_date") or date.today(),
            amount=amount,
            payment_method=data.get("payment_method") or "bank_transfer",
            reference_number=data.get("reference_number"),
            notes=data.get("notes"),
        )
        
        bill.payments.append(payment)
        bill.amount_paid += amount
        bill.balance_due = bill.total_amount - bill.amount_paid
        
        if bill.balance_due <= 0.01:
            bill.payment_status = "paid"
        else:
            bill.payment_status = "partially_paid"
            
        try:
            self._repo.flush_vendor_bill(bill)
            self._repo.commit()
            return payment
        except Exception:
            self._repo.rollback()
            raise

    # ── Vendor Bill Internal Helpers ─────────────────────────────────────

    def _populate_vendor_bill_items(self, bill: VendorBill, items_data: list[dict]) -> None:
        taxable = 0.0
        tax_total = 0.0
        grand = 0.0
        for item_data in items_data:
            product_id = item_data.get("product_id")
            quantity = float(item_data.get("quantity") or 0)
            if not product_id:
                raise ValidationError("Every vendor bill line requires a product.")
            if quantity <= 0:
                raise ValidationError("Vendor bill quantity must be greater than zero.")
            cost = float(item_data.get("purchase_cost") or item_data.get("unit_price") or item_data.get("rate") or 0)
            tax_rate = float(item_data.get("tax_rate") or 0)
            line_taxable = quantity * cost
            line_tax = line_taxable * tax_rate / 100
            total = line_taxable + line_tax
            import uuid
            bill.items.append(VendorBillItem(
                id=str(uuid.uuid4()),
                vendor_bill_id=bill.id,
                company_id=bill.company_id,
                product_id=product_id,
                description=item_data.get("description"),
                quantity=quantity,
                uom=item_data.get("uom") or item_data.get("unit_of_measure") or "Nos",
                purchase_cost=cost,
                tax_rate=tax_rate,
                tax_amount=line_tax,
                total_amount=total,
            ))
            taxable += line_taxable
            tax_total += line_tax
            
        bill.taxable_amount = taxable
        bill.tax_amount = tax_total
        bill.total_amount = taxable + tax_total - bill.credit_amount + bill.debit_amount
        bill.balance_due = bill.total_amount - bill.amount_paid
        
        # Don't auto-derive payment_status here anymore, so manual status can be preserved.
        # It is updated during actual VendorPayment logging in record_vendor_payment.

    def _apply_vendor_bill_stock(self, bill: VendorBill, direction: int) -> None:
        """Apply or reverse stock movements for a vendor bill.
        
        Also synchronises pricing: when direction > 0 (adding stock),
        the product's purchase_price and selling_price are updated from
        the bill line item so that the Product Master stays current.
        """
        warehouse = self._repo.get_default_warehouse(bill.company_id)
        if warehouse is None:
            warehouse = self._repo.create_warehouse(Warehouse(company_id=bill.company_id, name="Main Warehouse", is_default=True))
        for item in bill.items:
            if getattr(item, "is_deleted", False):
                continue
            quantity = float(item.quantity or 0) * direction
            inventory_item = self._get_or_create_item(bill.company_id, warehouse.id, item.product_id)
            inventory_item.quantity_on_hand += quantity
            product = self._repo.adjust_product_stock(item.product_id, quantity)
            self._check_low_stock(bill.company_id, product, quantity)
            if direction > 0:
                # Sync pricing from vendor bill to product master
                if float(item.purchase_cost or 0) > 0:
                    product.purchase_price = float(item.purchase_cost or 0)
                if item.uom:
                    product.unit_of_measure = item.uom
                if float(item.tax_rate or 0) >= 0:
                    product.tax_rate = float(item.tax_rate or 0)
            txn = StockTransaction(
                company_id=bill.company_id,
                inventory_item_id=inventory_item.id,
                transaction_type=TransactionType.IN if direction > 0 else TransactionType.OUT,
                quantity=quantity,
                reference_id=bill.id,
                notes=f"Vendor bill {bill.bill_number}",
            )
            self._repo.record_transaction_no_commit(txn)

    # ── Vendor Returns ───────────────────────────────────────────────────

    def create_vendor_return(self, company_id: str, data: dict) -> VendorReturn:
        vendor_id = data.get("vendor_id")
        bill_id = data.get("vendor_bill_id")
        return_number = data.get("return_number")
        if not vendor_id or not bill_id or not return_number:
            raise ValidationError("Vendor, Vendor Bill and Return Number are required.")
            
        items_data = data.get("items") or []
        if not items_data:
            raise ValidationError("At least one item is required.")

        v_return = VendorReturn(
            company_id=company_id,
            vendor_id=vendor_id,
            vendor_bill_id=bill_id,
            return_number=return_number,
            return_date=data.get("return_date") or date.today(),
            status="posted",
            notes=data.get("notes"),
        )
        
        total = 0.0
        for item_data in items_data:
            product_id = item_data.get("product_id")
            quantity = float(item_data.get("quantity") or 0)
            if not product_id or quantity <= 0:
                raise ValidationError("Valid product and quantity required for return items.")
            
            cost = float(item_data.get("purchase_cost") or item_data.get("unit_price") or 0)
            tax_rate = float(item_data.get("tax_rate") or 0)
            tax_amount = (quantity * cost) * (tax_rate / 100)
            line_total = (quantity * cost) + tax_amount
            
            v_return.items.append(VendorReturnItem(
                company_id=company_id,
                product_id=product_id,
                quantity=quantity,
                uom=item_data.get("uom") or "Nos",
                purchase_cost=cost,
                tax_rate=tax_rate,
                tax_amount=tax_amount,
                total_amount=line_total,
            ))
            total += line_total
            
        v_return.total_amount = total
        
        try:
            self._repo.flush_vendor_return(v_return)
            self._apply_vendor_return_stock(v_return, direction=-1)
            self._repo.commit()
            return v_return
        except Exception:
            self._repo.rollback()
            raise

    def cancel_vendor_return(self, return_id: str) -> VendorReturn:
        v_return = self._repo.get_vendor_return(return_id)
        if not v_return:
            raise EntityNotFoundError("VendorReturn", return_id)
        if v_return.status == "cancelled":
            raise ValidationError("Return is already cancelled.")
        try:
            self._apply_vendor_return_stock(v_return, direction=1)
            v_return.status = "cancelled"
            v_return.bump_version()
            self._repo.commit()
            return v_return
        except Exception:
            self._repo.rollback()
            raise

    def _apply_vendor_return_stock(self, v_return: VendorReturn, direction: int) -> None:
        warehouse = self._repo.get_default_warehouse(v_return.company_id)
        if warehouse is None:
            warehouse = self._repo.create_warehouse(Warehouse(company_id=v_return.company_id, name="Main Warehouse", is_default=True))
        for item in v_return.items:
            if getattr(item, "is_deleted", False):
                continue
            quantity = float(item.quantity or 0) * direction
            inventory_item = self._get_or_create_item(v_return.company_id, warehouse.id, item.product_id)
            inventory_item.quantity_on_hand += quantity
            product = self._repo.adjust_product_stock(item.product_id, quantity)
            self._check_low_stock(v_return.company_id, product, quantity)
            
            txn = StockTransaction(
                company_id=v_return.company_id,
                inventory_item_id=inventory_item.id,
                transaction_type=TransactionType.IN if direction > 0 else TransactionType.OUT,
                quantity=quantity,
                reference_id=v_return.id,
                notes=f"Vendor return {v_return.return_number}",
            )
            self._repo.record_transaction_no_commit(txn)
