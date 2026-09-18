"""
ZenithX ERP — Payment Service
"""

from typing import Dict, Any
from app.core.exceptions import ValidationError, EntityNotFoundError
from app.models.invoice import Payment, PaymentMethod
from app.repositories.payment_repository import PaymentRepository
from app.services.invoice_service import InvoiceService
from app.services.notification_service import NotificationService


class PaymentService:
    """Business logic for recording and tracking invoice payments."""

    def __init__(
        self,
        payment_repo: PaymentRepository,
        invoice_service: InvoiceService,
        notification_service: NotificationService | None = None,
    ):
        self._repo = payment_repo
        self._invoice_service = invoice_service
        self._notification_service = notification_service

    def record_payment(self, company_id: str, invoice_id: str, data: Dict[str, Any]) -> Payment:
        """Record a payment against an invoice and update its balance."""
        amount = float(data.get("amount", 0.0))
        if amount <= 0:
            raise ValidationError("Payment amount must be greater than zero.")

        # Check if overpaying
        invoice = self._invoice_service._repo.get_by_id(invoice_id)
        if not invoice:
            raise EntityNotFoundError("Invoice", invoice_id)

        if amount > invoice.balance_due:
            raise ValidationError(
                f"Payment amount (₹{amount}) cannot exceed balance due (₹{invoice.balance_due})."
            )

        if invoice.company_id != company_id:
            raise ValidationError("The selected invoice does not belong to the active company.")

        method = self._coerce_method(data.get("payment_method"))
        payment = Payment(
            company_id=company_id,
            invoice_id=invoice_id,
            amount=amount,
            payment_date=data.get("payment_date"),
            payment_method=method,
            reference_number=(data.get("reference_number") or "").strip() or None,
            remarks=(data.get("remarks") or "").strip() or None,
        )
        created_payment = self._repo.record_for_invoice(invoice, payment)
        
        if self._notification_service:
            self._notification_service.broadcast_event(
                company_id=company_id,
                event_type="payment_received",
                title="Payment Received",
                message=f"Received ₹{amount:,.2f} for Invoice {invoice.invoice_number} via {method.name}.",
                severity="success",
                entity_type="invoice",
                entity_id=invoice.id
            )
            
        return created_payment

    def get_payment_history(self, invoice_id: str) -> list[Payment]:
        """Return the persisted payment history for an invoice."""
        return self._repo.get_by_invoice(invoice_id)

    @staticmethod
    def _coerce_method(value: Any) -> PaymentMethod:
        normalized = str(value or PaymentMethod.BANK_TRANSFER.value).lower().replace(" ", "_")
        for method in PaymentMethod:
            if normalized in (method.name.lower(), method.value):
                return method
        raise ValidationError("Select a valid payment method.")
