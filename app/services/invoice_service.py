"""
ZenithX ERP — Invoice Service
"""

import logging
from typing import Dict, Any, Optional
from datetime import date, timedelta

from app.core.exceptions import ValidationError, EntityNotFoundError
from app.models.invoice import Invoice, InvoiceItem, InvoiceType, InvoiceStatus, Payment, PaymentMethod
from app.repositories.invoice_repository import InvoiceRepository
from app.repositories.product_repository import ProductRepository
from app.repositories.base_repository import BaseRepository
from app.models.customer import Customer
from app.models.company import Company
from app.services.gst_service import GSTService
from app.services.pdf_service import PDFService
from app.services.inventory_service import InventoryService
from app.repositories.quotation_repository import QuotationRepository
from app.models.quotation import QuotationStatus

logger = logging.getLogger(__name__)

PAYMENT_TERMS_DAYS = {
    "Due on Receipt": 0,
    "Net 7": 7,
    "Net 15": 15,
    "Net 30": 30,
    "Net 45": 45,
    "Net 60": 60,
}


class InvoiceService:
    """Business logic for Invoices."""

    def __init__(
        self,
        invoice_repo: InvoiceRepository,
        customer_repo: BaseRepository[Customer],
        company_repo: BaseRepository[Company],
        product_repo: ProductRepository,
        pdf_service: PDFService,
        inventory_service: InventoryService,
        quotation_repo: QuotationRepository | None = None,
    ):
        self._repo = invoice_repo
        self._customer_repo = customer_repo
        self._company_repo = company_repo
        self._product_repo = product_repo
        self._pdf_service = pdf_service
        self._inventory_service = inventory_service
        self._quotation_repo = quotation_repo
        self._gst_service = GSTService()

    def get_invoices(self, company_id: str, **filters) -> dict:
        """Return paginated invoice rows for a company."""
        return self._repo.get_all(company_id=company_id, **filters)

    def get_invoice(self, invoice_id: str) -> Invoice:
        """Return an invoice or raise a meaningful not-found error."""
        invoice = self._repo.get_by_id(invoice_id)
        if not invoice:
            raise EntityNotFoundError("Invoice", invoice_id)
        return invoice

    def delete_invoice(self, invoice_id: str) -> bool:
        """Soft-delete an invoice."""
        invoice = self.get_invoice(invoice_id)
        self._restore_stock(invoice)
        if not self._repo.soft_delete(invoice_id):
            raise EntityNotFoundError("Invoice", invoice_id)
        return True

    def generate_invoice_pdf(self, invoice_id: str) -> str:
        """Generate and persist a PDF for an invoice."""
        invoice = self._repo.get_for_print(invoice_id)
        if not invoice:
            raise EntityNotFoundError("Invoice", invoice_id)
        company = self._company_repo.get_by_id(invoice.company_id)
        if not company:
            raise EntityNotFoundError("Company", invoice.company_id)
        customer = self._customer_repo.get_by_id(invoice.customer_id)
        if not customer:
            raise EntityNotFoundError("Customer", invoice.customer_id)
        return self._pdf_service.generate_invoice_pdf(invoice, company, customer)

    def create_invoice(self, company_id: str, data: Dict[str, Any]) -> Invoice:
        """Create a new invoice and calculate all totals/taxes."""
        customer_id = data.get("customer_id")
        if not customer_id:
            raise ValidationError("Customer is required to create an invoice.")

        customer = self._customer_repo.get_by_id(customer_id)
        if not customer:
            raise EntityNotFoundError("Customer", customer_id)

        company = self._company_repo.get_by_id(company_id)
        if not company:
            raise EntityNotFoundError("Company", company_id)

        # Auto-generate number if not provided
        invoice_number = data.get("invoice_number")
        if not invoice_number:
            prefix = company.invoice_prefix or "INV"
            doc_date = data.get("invoice_date") or date.today()
            seq = self._repo.get_next_sequence(company_id, prefix, doc_date=doc_date)
            fmt_id = getattr(company, "invoice_number_format", None) or "PREFIX_SEQ_FY_SHORT"
            invoice_number = self._gst_service.generate_invoice_number(
                prefix, sequence=seq, format_id=fmt_id, doc_date=doc_date
            )

        # Determine if inter-state
        seller_gstin = company.gstin
        buyer_gstin = customer.gstin
        is_inter_state = self._gst_service.is_inter_state_supply(seller_gstin, buyer_gstin)

        invoice = Invoice(
            company_id=company_id,
            invoice_number=invoice_number,
            customer_id=customer_id,
            is_inter_state=is_inter_state,
        )
        original_invoice_id = data.get("original_invoice_id")
        if original_invoice_id:
            invoice.original_invoice_id = original_invoice_id
        header_data = self._invoice_header_data(data)
        self._apply_due_date(invoice, header_data)
        invoice.update_from_dict(header_data)

        # Validate and create items
        items_data = data.get("items", [])
        self._validate_invoice_items(items_data)
        for i, item_data in enumerate(items_data):
            item = InvoiceItem(company_id=company_id, sort_order=i)
            item.update_from_dict(item_data)
            invoice.items.append(item)

        self._recalculate_invoice(invoice)
        self._replace_payments(invoice, data)
        self._sync_payment_state(invoice)
        self._apply_stock_deduction(invoice)
        return self._repo.create(invoice)

    def build_preview_invoice(self, company_id: str, data: Dict[str, Any]) -> Invoice:
        """Build an in-memory invoice for preview calculations without saving."""
        customer_id = data.get("customer_id")
        if not customer_id:
            raise ValidationError("Customer is required to preview invoice.")

        customer = self._customer_repo.get_by_id(customer_id)
        if not customer:
            raise EntityNotFoundError("Customer", customer_id)

        company = self._company_repo.get_by_id(company_id)
        if not company:
            raise EntityNotFoundError("Company", company_id)

        # Auto-generate dummy number if not provided
        invoice_number = data.get("invoice_number") or "PREVIEW"

        seller_gstin = company.gstin
        buyer_gstin = customer.gstin
        is_inter_state = self._gst_service.is_inter_state_supply(seller_gstin, buyer_gstin)

        invoice = Invoice(
            id="preview_id",
            company_id=company_id,
            invoice_number=invoice_number,
            customer_id=customer_id,
            is_inter_state=is_inter_state,
            reverse_charge=data.get("reverse_charge", False),
            invoice_type=data.get("invoice_type", InvoiceType.TAX_INVOICE.value),
            invoice_date=data.get("invoice_date", date.today()),
        )
        original_invoice_id = data.get("original_invoice_id")
        if original_invoice_id:
            invoice.original_invoice_id = original_invoice_id
        header_data = self._invoice_header_data(data)
        self._apply_due_date(invoice, header_data)
        invoice.update_from_dict(header_data)

        # Assign customer relationship for the PDF generator
        invoice.customer = customer

        items_data = data.get("items", [])
        self._validate_invoice_items(items_data)
        for i, item_data in enumerate(items_data):
            item = InvoiceItem(id=f"preview_item_{i}", company_id=company_id, sort_order=i)
            item.update_from_dict(item_data)
            invoice.items.append(item)

        self._recalculate_invoice(invoice)
        self._replace_payments(invoice, data)
        self._sync_payment_state(invoice)

        # Do not apply stock deduction or save to DB
        return invoice

    def create_from_quotation(self, company_id: str, quotation_id: str, data: Dict[str, Any] | None = None) -> Invoice:
        """Convert a quotation/estimate/BOQ into a real invoice."""
        if not self._quotation_repo:
            raise ValidationError("Quotation conversion is not available in this application session.")

        # 1. Idempotency check: If an invoice already exists for this quotation, return it immediately.
        existing = self._repo._session.query(Invoice).filter_by(
            company_id=company_id, quotation_id=quotation_id, is_deleted=False
        ).first()
        if existing:
            return existing

        quotation = self._quotation_repo.get_quotation_with_details(quotation_id)
        if not quotation or quotation.company_id != company_id:
            raise EntityNotFoundError("Quotation", quotation_id)
        if quotation.is_deleted:
            raise ValidationError("Deleted quotations cannot be converted to invoices.")

        payload = dict(data or {})
        payload.setdefault("customer_id", quotation.customer_id)
        payload.setdefault("quotation_id", quotation.id)
        payload.setdefault("invoice_date", date.today())
        payload.setdefault("payment_terms", "Net 30")
        payload["items"] = []

        sort_order = 0
        for room in quotation.rooms:
            for line in room.line_items:
                payload["items"].append({
                    "company_id": company_id,
                    "product_id": line.product_id,
                    "service_id": line.service_id,
                    "description": line.description,
                    "quantity": float(line.quantity or 0),
                    "unit": line.unit or "Nos",
                    "rate": float(line.unit_price or 0),
                    "tax_rate": float(line.tax_rate or 0),
                    "sort_order": sort_order,
                })
                sort_order += 1

        if not payload["items"]:
            raise ValidationError("Quotation has no billable line items to convert.")

        from sqlalchemy.exc import IntegrityError

        invoice = None
        max_retries = 3
        for attempt in range(max_retries):
            # Check again in case another thread committed it
            existing = self._repo._session.query(Invoice).filter_by(
                company_id=company_id, quotation_id=quotation_id, is_deleted=False
            ).first()
            if existing:
                return existing

            try:
                # self.create_invoice calls _repo.create() which does its own commit/rollback
                invoice = self.create_invoice(company_id, payload)

                # If create_invoice succeeded, now we update quotation
                quotation.status = QuotationStatus.ACCEPTED
                quotation.bump_version()
                self._quotation_repo.update(quotation)
                break  # Success
            except IntegrityError as e:
                if "invoices.invoice_number" in str(e):
                    if attempt == max_retries - 1:
                        raise ValidationError("Failed to generate unique invoice number after multiple retries.")
                    # Let the loop retry and get a new sequence number
                    continue
                raise # Re-raise if it's a different IntegrityError

        return invoice

    def _recalculate_invoice(self, invoice: Invoice) -> None:
        """Calculate line item totals, taxes, and grand total."""
        subtotal = 0.0
        cgst_total = 0.0
        sgst_total = 0.0
        igst_total = 0.0

        for item in invoice.items:
            # Base calculation
            qty = item.quantity or 0.0
            rate = item.rate or 0.0
            item.discount_percent = 0.0
            item.discount_amount = 0.0

            taxable = qty * rate
            item.taxable_amount = taxable

            # Tax calculation
            tax_rate = item.tax_rate or 0.0
            taxes = self._gst_service.calculate_gst(taxable, tax_rate, invoice.is_inter_state)

            item.cgst_amount = taxes["cgst"]
            item.sgst_amount = taxes["sgst"]
            item.igst_amount = taxes["igst"]
            item.cess_amount = 0.0
            item.total = taxable + taxes["total_tax"]

            # Accumulate for invoice
            subtotal += taxable
            cgst_total += taxes["cgst"]
            sgst_total += taxes["sgst"]
            igst_total += taxes["igst"]

        invoice.subtotal = subtotal
        invoice.cgst_total = cgst_total
        invoice.sgst_total = sgst_total
        invoice.igst_total = igst_total
        invoice.cess_total = 0.0
        invoice.discount_amount = 0.0

        total = subtotal + cgst_total + sgst_total + igst_total

        # Round off
        rounded, diff = self._gst_service.round_off_amount(total)
        invoice.round_off = diff
        invoice.grand_total = rounded
        invoice.balance_due = rounded - (invoice.amount_paid or 0.0)

        # Amount in words
        invoice.amount_in_words = self._gst_service.amount_in_words(rounded)

    def update_invoice(self, invoice_id: str, data: Dict[str, Any]) -> Invoice:
        invoice = self._repo.get_by_id(invoice_id)
        if not invoice:
            raise EntityNotFoundError("Invoice", invoice_id)

        if invoice.status in (InvoiceStatus.PAID, InvoiceStatus.CANCELLED):
            raise ValidationError(f"Cannot update {invoice.status.name} invoice.")

        if "items" in data:
            self._restore_stock(invoice)

        header_data = self._invoice_header_data(data)
        self._apply_due_date(invoice, header_data)
        invoice.update_from_dict(header_data)

        # Update items if provided
        if "items" in data:
            self._validate_invoice_items(data["items"])
            invoice.items.clear()
            for i, item_data in enumerate(data["items"]):
                item = InvoiceItem(company_id=invoice.company_id, sort_order=i)
                item.update_from_dict(item_data)
                invoice.items.append(item)

        self._recalculate_invoice(invoice)
        if self._has_payment_payload(data):
            self._replace_payments(invoice, data)
        self._sync_payment_state(invoice)
        if "items" in data:
            self._apply_stock_deduction(invoice)
        return self._repo.update(invoice)

    def _invoice_header_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        payment_keys = {
            "items",
            "payment_method",
            "payment_date",
            "payment_reference_number",
            "payment_remarks",
        }
        return {key: value for key, value in data.items() if key not in payment_keys}

    def _apply_due_date(self, invoice: Invoice, header_data: Dict[str, Any]) -> None:
        if header_data.get("due_date"):
            return
        invoice_date = header_data.get("invoice_date") or invoice.invoice_date or date.today()
        terms = header_data.get("payment_terms") or invoice.payment_terms or "Net 30"
        days = PAYMENT_TERMS_DAYS.get(str(terms), 30)
        header_data["due_date"] = invoice_date + timedelta(days=days)

    def _has_payment_payload(self, data: Dict[str, Any]) -> bool:
        return any(key in data for key in ("amount_paid", "payment_method", "payment_date", "payment_reference_number"))

    def _replace_payments(self, invoice: Invoice, data: Dict[str, Any]) -> None:
        invoice.payments.clear()
        amount = float(data.get("amount_paid") or 0)
        if amount <= 0:
            return
        method_value = str(data.get("payment_method") or PaymentMethod.BANK_TRANSFER.value)
        method = self._coerce_payment_method(method_value)
        payment = Payment(
            company_id=invoice.company_id,
            payment_date=data.get("payment_date") or date.today(),
            amount=amount,
            payment_method=method,
            reference_number=data.get("payment_reference_number") or data.get("reference_number"),
            remarks=data.get("payment_remarks"),
            notes=data.get("payment_remarks"),
        )
        invoice.payments.append(payment)

    def _coerce_payment_method(self, value: str) -> PaymentMethod:
        normalized = value.lower().replace(" ", "_")
        for method in PaymentMethod:
            if method.value == normalized or method.name.lower() == normalized:
                return method
        return PaymentMethod.BANK_TRANSFER

    def _sync_payment_state(self, invoice: Invoice) -> None:
        paid = sum(float(payment.amount or 0) for payment in invoice.payments if not getattr(payment, "is_deleted", False))
        invoice.amount_paid = min(paid, float(invoice.grand_total or 0))
        invoice.balance_due = max(float(invoice.grand_total or 0) - invoice.amount_paid, 0.0)
        if invoice.amount_paid <= 0:
            invoice.status = InvoiceStatus.PENDING
        elif invoice.balance_due <= 0:
            invoice.status = InvoiceStatus.PAID
        else:
            invoice.status = InvoiceStatus.PARTIALLY_PAID

    def _apply_stock_deduction(self, invoice: Invoice) -> None:
        for item in invoice.items:
            if not item.product_id:
                continue
            product = self._product_repo.get_by_id(item.product_id)
            if not product or not product.track_inventory:
                continue
            qty = float(item.quantity or 0)

            if product.current_stock < qty:
                raise ValidationError(
                    f"Insufficient stock for {product.name}. Available: {product.current_stock:g}, required: {qty:g}."
                )
            new_stock = float(product.current_stock or 0) - qty
            stock_change = -qty

            product.current_stock = new_stock
            product.bump_version()
            self._inventory_service.record_invoice_movement(invoice.company_id, product.id, stock_change, invoice.id, product.current_stock)

    def _restore_stock(self, invoice: Invoice) -> None:
        for item in invoice.items:
            if not item.product_id:
                continue
            product = self._product_repo.get_by_id(item.product_id)
            if not product or not product.track_inventory:
                continue
            qty = float(item.quantity or 0)

            new_stock = float(product.current_stock or 0) + qty
            stock_change = qty

            product.current_stock = new_stock
            product.bump_version()
            self._inventory_service.record_invoice_movement(invoice.company_id, product.id, stock_change, invoice.id, product.current_stock)

    def update_payment_status(self, invoice_id: str, amount_paid: float) -> Invoice:
        """Called by PaymentService when a payment is recorded."""
        invoice = self._repo.get_by_id(invoice_id)
        if not invoice:
            raise EntityNotFoundError("Invoice", invoice_id)

        invoice.amount_paid = amount_paid
        invoice.balance_due = invoice.grand_total - amount_paid

        if invoice.balance_due <= 0:
            invoice.status = InvoiceStatus.PAID
        elif invoice.amount_paid > 0:
            invoice.status = InvoiceStatus.PARTIALLY_PAID

        return self._repo.update(invoice)

    def _validate_invoice_items(self, items_data: list) -> None:
        """Validate invoice line items for duplicates, negative qty/rates."""
        if not items_data:
            return
        seen_product_ids: set[str] = set()
        for index, item_data in enumerate(items_data, start=1):
            product_id = item_data.get("product_id")
            if product_id:
                if product_id in seen_product_ids:
                    raise ValidationError(f"Row {index}: Duplicate product. Each product should appear only once.")
                seen_product_ids.add(product_id)
            quantity = float(item_data.get("quantity") or 0)
            if quantity < 0:
                raise ValidationError(f"Row {index}: Quantity cannot be negative.")
            rate = float(item_data.get("unit_price") or item_data.get("rate") or 0)
            if rate < 0:
                raise ValidationError(f"Row {index}: Rate/Price cannot be negative.")


