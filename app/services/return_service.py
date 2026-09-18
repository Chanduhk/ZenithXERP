"""
ZenithX ERP — Returns Service

Standalone service classes for SalesReturn and VendorReturn.
Follows the same constructor-injection pattern as InvoiceService.

SalesReturn workflow:
  1. Customer sends back goods from a posted Invoice
  2. Stock goes UP (customer returns goods to warehouse)
  3. Cancelling the return reverses the stock

VendorReturn workflow:
  1. Company returns defective/excess goods to Vendor against a VendorBill
  2. Stock goes DOWN (goods leave the warehouse back to vendor)
  3. Cancelling the return reverses the stock
"""

from __future__ import annotations

import logging
import time
from datetime import date
from typing import Any, Dict, List, Optional

from app.core.exceptions import EntityNotFoundError, ValidationError
from app.models.invoice import SalesReturn, SalesReturnItem
from app.models.inventory import (
    VendorReturn,
    VendorReturnItem,
    StockTransaction,
    TransactionType,
    Warehouse,
    InventoryItem,
)
from app.repositories.returns_repository import SalesReturnRepository, VendorReturnRepository
from app.repositories.invoice_repository import InvoiceRepository
from app.repositories.inventory_repository import InventoryRepository

logger = logging.getLogger(__name__)


# ── Sales Return Service ───────────────────────────────────────────────────────


class SalesReturnService:
    """Business logic for customer Sales Returns."""

    def __init__(
        self,
        repo: SalesReturnRepository,
        invoice_repo: InvoiceRepository,
        inventory_repo: InventoryRepository,
    ) -> None:
        self._repo = repo
        self._invoice_repo = invoice_repo
        self._inventory_repo = inventory_repo

    # ── Queries ───────────────────────────────────────────────────────────

    def list_returns(
        self,
        company_id: str,
        customer_id: Optional[str] = None,
        invoice_id: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[SalesReturn]:
        return self._repo.get_all_for_company(company_id, customer_id, invoice_id, search)

    def get_return(self, return_id: str) -> SalesReturn:
        sr = self._repo.get_with_details(return_id)
        if not sr:
            raise EntityNotFoundError("SalesReturn", return_id)
        return sr

    # ── Internal Builder ──────────────────────────────────────────────────

    def _build_return_object(
        self, company_id: str, data: Dict[str, Any], preview: bool = False
    ) -> SalesReturn:
        customer_id = data.get("customer_id") or ""
        invoice_id = data.get("invoice_id") or ""

        if not customer_id:
            raise ValidationError("Customer is required.")
        if not invoice_id:
            raise ValidationError("Invoice is required.")

        items_data: List[Dict] = data.get("items") or []
        if not items_data:
            raise ValidationError("At least one return item is required.")

        return_number = (
            data.get("return_number")
            or (f"PREVIEW" if preview else f"SRET-{int(time.time())}")
        )
        return_date = data.get("return_date") or date.today()

        import uuid
        sr_id = str(uuid.uuid4())
        sr = SalesReturn(
            id=sr_id,
            company_id=company_id,
            customer_id=customer_id,
            invoice_id=invoice_id,
            return_number=return_number,
            return_date=return_date,
            status="posted",
            notes=data.get("notes"),
        )

        grand_total = 0.0
        for idx, item_data in enumerate(items_data, start=1):
            product_id = item_data.get("product_id") or ""
            if not product_id:
                raise ValidationError(f"Row {idx}: product_id is required.")

            qty = float(item_data.get("quantity") or 0)
            if qty <= 0:
                raise ValidationError(f"Row {idx}: quantity must be > 0.")

            rate = float(item_data.get("rate") or 0)
            tax_rate = float(item_data.get("tax_rate") or 0)
            taxable = qty * rate
            tax_amount = taxable * tax_rate / 100
            line_total = taxable + tax_amount

            sr.items.append(
                SalesReturnItem(
                    id=str(uuid.uuid4()),
                    sales_return_id=sr_id,
                    company_id=company_id,
                    product_id=product_id,
                    quantity=qty,
                    unit=item_data.get("unit") or "Nos",
                    rate=rate,
                    tax_rate=tax_rate,
                    tax_amount=round(tax_amount, 2),
                    total_amount=round(line_total, 2),
                )
            )
            grand_total += line_total

        sr.total_amount = round(grand_total, 2)
        return sr

    # ── Preview ───────────────────────────────────────────────────────────

    def build_preview(self, company_id: str, data: Dict[str, Any]) -> SalesReturn:
        """Build a transient (unsaved) SalesReturn for frontend preview."""
        sr = self._build_return_object(company_id, data, preview=True)
        # Assign dummy IDs so the Pydantic schema doesn't choke on None
        sr.id = "preview"
        for i, item in enumerate(sr.items):
            item.id = f"preview_item_{i}"
        return sr

    # ── Create ────────────────────────────────────────────────────────────

    def create_return(self, company_id: str, data: Dict[str, Any]) -> SalesReturn:
        customer_id = data.get("customer_id") or ""
        invoice_id = data.get("invoice_id") or ""

        # Validate invoice exists and belongs to the company + customer
        invoice = self._invoice_repo.get_by_id(invoice_id)
        if not invoice or invoice.company_id != company_id:
            raise EntityNotFoundError("Invoice", invoice_id)
        if invoice.customer_id != customer_id:
            raise ValidationError("Invoice does not belong to the selected customer.")

        # Build a map of how much was invoiced per product
        invoiced_qty: Dict[str, float] = {}
        for item in invoice.items:
            if not getattr(item, "is_deleted", False) and item.product_id:
                invoiced_qty[item.product_id] = (
                    invoiced_qty.get(item.product_id, 0.0) + float(item.quantity or 0)
                )

        # Build a map of how much has already been returned (non-cancelled)
        existing = self._repo.get_non_cancelled_for_invoice(company_id, invoice_id)
        returned_qty: Dict[str, float] = {}
        for r in existing:
            for item in r.items:
                if not getattr(item, "is_deleted", False):
                    returned_qty[item.product_id] = (
                        returned_qty.get(item.product_id, 0.0) + float(item.quantity or 0)
                    )

        # Validate return quantities don't exceed allowed
        for idx, item_data in enumerate(data.get("items") or [], start=1):
            pid = item_data.get("product_id") or ""
            qty = float(item_data.get("quantity") or 0)
            invoiced = invoiced_qty.get(pid, 0.0)
            already_returned = returned_qty.get(pid, 0.0)
            max_returnable = invoiced - already_returned
            if qty > max_returnable:
                raise ValidationError(
                    f"Row {idx}: Cannot return {qty}. Max returnable is {max_returnable:.2f}."
                )

        new_return = self._build_return_object(company_id, data, preview=False)
        try:
            saved = self._repo.add_and_flush(new_return)

            # Stock adjustment: customer returns goods → stock goes UP (+1)
            self._adjust_stock(saved, direction=1)
            self._repo.commit()
            return self._repo.get_with_details(saved.id)
        except Exception:
            self._repo.rollback()
            raise

    # ── Cancel ────────────────────────────────────────────────────────────

    def cancel_return(self, return_id: str, company_id: str) -> SalesReturn:
        sr = self._repo.get_with_details(return_id)
        if not sr:
            raise EntityNotFoundError("SalesReturn", return_id)
        if sr.company_id != company_id:
            raise EntityNotFoundError("SalesReturn", return_id)
        if sr.status == "cancelled":
            raise ValidationError("Return is already cancelled.")

        # Reverse the stock: customer return reversal → stock goes DOWN (−1)
        self._adjust_stock(sr, direction=-1)
        sr.status = "cancelled"
        sr.bump_version()
        try:
            self._repo.commit()
        except Exception:
            self._repo.rollback()
            raise

        return self._repo.get_with_details(return_id)

    # ── Stock Helper ──────────────────────────────────────────────────────

    def _adjust_stock(self, sales_return: SalesReturn, direction: int) -> None:
        """
        direction=+1  → stock increases  (customer returned goods)
        direction=−1  → stock decreases  (reversal of a cancellation)
        """
        from app.models.product import Product as ProductModel

        company_id = sales_return.company_id
        warehouse = self._inventory_repo.get_default_warehouse(company_id)
        if warehouse is None:
            warehouse = self._inventory_repo.create_warehouse(
                Warehouse(company_id=company_id, name="Main Warehouse", is_default=True)
            )

        for item in sales_return.items:
            if getattr(item, "is_deleted", False):
                continue

            qty_delta = float(item.quantity or 0) * direction
            inv_item = self._inventory_repo.get_inventory_item(company_id, warehouse.id, item.product_id)
            if inv_item is None:
                if direction < 0:
                    # Can't decrease stock for a product we've never tracked
                    continue
                # Seed from product.current_stock so ledger starts in sync
                product_obj = self._inventory_repo._session.get(ProductModel, item.product_id)
                seed_stock = float(product_obj.current_stock or 0) if product_obj else 0.0
                inv_item = InventoryItem(
                    company_id=company_id,
                    warehouse_id=warehouse.id,
                    product_id=item.product_id,
                    quantity_on_hand=seed_stock,
                    quantity_reserved=0.0,
                    reorder_level=0.0,
                )
                inv_item = self._inventory_repo.create_inventory_item(inv_item)

            if direction < 0 and inv_item.quantity_on_hand + qty_delta < 0:
                raise ValidationError(
                    f"Insufficient stock to reverse return for product {item.product_id}. "
                    f"Available: {inv_item.quantity_on_hand:.2f}"
                )

            inv_item.quantity_on_hand += qty_delta
            self._inventory_repo.adjust_product_stock(item.product_id, qty_delta)

            txn = StockTransaction(
                company_id=company_id,
                inventory_item_id=inv_item.id,
                transaction_type=TransactionType.IN if direction > 0 else TransactionType.OUT,
                quantity=abs(qty_delta),
                reference_id=sales_return.id,
                notes=f"Sales return {sales_return.return_number}",
            )
            self._inventory_repo.record_transaction_no_commit(txn)


# ── Vendor Return Service ──────────────────────────────────────────────────────


class VendorReturnService:
    """Business logic for Vendor Returns (goods sent back to supplier)."""

    def __init__(
        self,
        repo: VendorReturnRepository,
        inventory_repo: InventoryRepository,
    ) -> None:
        self._repo = repo
        self._inventory_repo = inventory_repo

    # ── Queries ───────────────────────────────────────────────────────────

    def list_returns(
        self,
        company_id: str,
        vendor_id: Optional[str] = None,
        vendor_bill_id: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[VendorReturn]:
        return self._repo.get_all_for_company(company_id, vendor_id, vendor_bill_id, search)

    def get_return(self, return_id: str) -> VendorReturn:
        vr = self._repo.get_with_details(return_id)
        if not vr:
            raise EntityNotFoundError("VendorReturn", return_id)
        return vr

    # ── Internal Builder ──────────────────────────────────────────────────

    def _build_return_object(
        self, company_id: str, data: Dict[str, Any], preview: bool = False
    ) -> VendorReturn:
        vendor_id = data.get("vendor_id") or ""
        vendor_bill_id = data.get("vendor_bill_id") or ""

        if not vendor_id:
            raise ValidationError("Vendor is required.")
        if not vendor_bill_id:
            raise ValidationError("Vendor Bill is required.")

        items_data: List[Dict] = data.get("items") or []
        if not items_data:
            raise ValidationError("At least one return item is required.")

        return_number = (
            data.get("return_number")
            or (f"PREVIEW" if preview else f"VRET-{int(time.time())}")
        )
        return_date = data.get("return_date") or date.today()

        import uuid
        vr_id = str(uuid.uuid4())
        vr = VendorReturn(
            id=vr_id,
            company_id=company_id,
            vendor_id=vendor_id,
            vendor_bill_id=vendor_bill_id,
            return_number=return_number,
            return_date=return_date,
            status="posted",
            notes=data.get("notes"),
        )

        grand_total = 0.0
        for idx, item_data in enumerate(items_data, start=1):
            product_id = item_data.get("product_id") or ""
            if not product_id:
                raise ValidationError(f"Row {idx}: product_id is required.")

            qty = float(item_data.get("quantity") or 0)
            if qty <= 0:
                raise ValidationError(f"Row {idx}: quantity must be > 0.")

            # Frontend may send purchase_cost or rate
            cost = float(
                item_data.get("purchase_cost")
                or item_data.get("rate")
                or 0
            )
            tax_rate = float(item_data.get("tax_rate") or 0)
            uom = item_data.get("uom") or item_data.get("unit") or "Nos"
            taxable = qty * cost
            tax_amount = taxable * tax_rate / 100
            line_total = taxable + tax_amount

            vr.items.append(
                VendorReturnItem(
                    id=str(uuid.uuid4()),
                    vendor_return_id=vr_id,
                    company_id=company_id,
                    product_id=product_id,
                    quantity=qty,
                    uom=uom,
                    purchase_cost=cost,
                    tax_rate=tax_rate,
                    tax_amount=round(tax_amount, 2),
                    total_amount=round(line_total, 2),
                )
            )
            grand_total += line_total

        vr.total_amount = round(grand_total, 2)
        return vr

    # ── Preview ───────────────────────────────────────────────────────────

    def build_preview(self, company_id: str, data: Dict[str, Any]) -> VendorReturn:
        """Build a transient (unsaved) VendorReturn for frontend preview."""
        vr = self._build_return_object(company_id, data, preview=True)
        vr.id = "preview"
        for i, item in enumerate(vr.items):
            item.id = f"preview_item_{i}"
        return vr

    # ── Create ────────────────────────────────────────────────────────────

    def create_return(self, company_id: str, data: Dict[str, Any]) -> VendorReturn:
        vendor_id = data.get("vendor_id") or ""
        vendor_bill_id = data.get("vendor_bill_id") or ""

        # Validate vendor bill exists
        bill = self._inventory_repo.get_vendor_bill(vendor_bill_id)
        if not bill or bill.company_id != company_id:
            raise EntityNotFoundError("VendorBill", vendor_bill_id)
        if bill.vendor_id != vendor_id:
            raise ValidationError("Vendor Bill does not belong to the selected vendor.")

        # Build a map of how much was billed per product
        billed_qty: Dict[str, float] = {}
        for item in bill.items:
            if not getattr(item, "is_deleted", False) and item.product_id:
                billed_qty[item.product_id] = (
                    billed_qty.get(item.product_id, 0.0) + float(item.quantity or 0)
                )

        # Build a map of how much has already been returned (non-cancelled)
        existing = self._repo.get_non_cancelled_for_bill(company_id, vendor_bill_id)
        returned_qty: Dict[str, float] = {}
        for r in existing:
            for item in r.items:
                if not getattr(item, "is_deleted", False):
                    returned_qty[item.product_id] = (
                        returned_qty.get(item.product_id, 0.0) + float(item.quantity or 0)
                    )

        # Validate return quantities
        for idx, item_data in enumerate(data.get("items") or [], start=1):
            pid = item_data.get("product_id") or ""
            qty = float(item_data.get("quantity") or 0)
            billed = billed_qty.get(pid, 0.0)
            already_returned = returned_qty.get(pid, 0.0)
            max_returnable = billed - already_returned
            if qty > max_returnable:
                raise ValidationError(
                    f"Row {idx}: Cannot return {qty}. Max returnable is {max_returnable:.2f}."
                )

        new_return = self._build_return_object(company_id, data, preview=False)
        try:
            saved = self._repo.add_and_flush(new_return)

            # Stock adjustment: company returns goods to vendor → stock goes DOWN (−1)
            self._adjust_stock(saved, direction=-1)
            self._repo.commit()
            return self._repo.get_with_details(saved.id)
        except Exception:
            self._repo.rollback()
            raise

    # ── Cancel ────────────────────────────────────────────────────────────

    def cancel_return(self, return_id: str, company_id: str) -> VendorReturn:
        vr = self._repo.get_with_details(return_id)
        if not vr:
            raise EntityNotFoundError("VendorReturn", return_id)
        if vr.company_id != company_id:
            raise EntityNotFoundError("VendorReturn", return_id)
        if vr.status == "cancelled":
            raise ValidationError("Return is already cancelled.")

        # Reverse the stock: vendor return reversal → stock goes UP (+1)
        self._adjust_stock(vr, direction=1)
        vr.status = "cancelled"
        vr.bump_version()
        try:
            self._repo.commit()
        except Exception:
            self._repo.rollback()
            raise

        return self._repo.get_with_details(return_id)

    # ── Stock Helper ──────────────────────────────────────────────────────

    def _adjust_stock(self, vendor_return: VendorReturn, direction: int) -> None:
        """
        direction=−1  → stock decreases  (goods sent back to vendor)
        direction=+1  → stock increases  (reversal when cancelling the return)
        """
        from app.models.product import Product as ProductModel

        company_id = vendor_return.company_id
        warehouse = self._inventory_repo.get_default_warehouse(company_id)
        if warehouse is None:
            warehouse = self._inventory_repo.create_warehouse(
                Warehouse(company_id=company_id, name="Main Warehouse", is_default=True)
            )

        for item in vendor_return.items:
            if getattr(item, "is_deleted", False):
                continue

            qty_delta = float(item.quantity or 0) * direction
            inv_item = self._inventory_repo.get_inventory_item(company_id, warehouse.id, item.product_id)
            if inv_item is None:
                # Seed the InventoryItem from product.current_stock so the
                # warehouse ledger stays in sync from the very first return.
                product_obj = self._inventory_repo._session.get(ProductModel, item.product_id)
                seed_stock = float(product_obj.current_stock or 0) if product_obj else 0.0
                inv_item = InventoryItem(
                    company_id=company_id,
                    warehouse_id=warehouse.id,
                    product_id=item.product_id,
                    quantity_on_hand=seed_stock,
                    quantity_reserved=0.0,
                    reorder_level=0.0,
                )
                inv_item = self._inventory_repo.create_inventory_item(inv_item)

            if direction < 0 and inv_item.quantity_on_hand + qty_delta < 0:
                raise ValidationError(
                    f"Insufficient stock to return product {item.product_id}. "
                    f"Available: {inv_item.quantity_on_hand:.2f}"
                )

            inv_item.quantity_on_hand += qty_delta
            self._inventory_repo.adjust_product_stock(item.product_id, qty_delta)

            txn = StockTransaction(
                company_id=company_id,
                inventory_item_id=inv_item.id,
                transaction_type=TransactionType.OUT if direction < 0 else TransactionType.IN,
                quantity=abs(qty_delta),
                reference_id=vendor_return.id,
                notes=f"Vendor return {vendor_return.return_number}",
            )
            self._inventory_repo.record_transaction_no_commit(txn)
