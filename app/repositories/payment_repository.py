"""
ZenithX ERP — Payment Repository
"""

from typing import List, Optional
from datetime import date
from sqlalchemy.orm import Session
from sqlalchemy import select, func

from app.models.invoice import Invoice, InvoiceStatus, Payment
from app.repositories.base_repository import BaseRepository
from app.database.session import DatabaseSession


class PaymentRepository(BaseRepository[Payment]):
    """Repository for Payment CRUD and queries."""

    def __init__(self, session: Session):
        super().__init__(Payment, session)

    def get_by_invoice(self, invoice_id: str) -> List[Payment]:
        result = self._session.execute(
            select(Payment).where(
                Payment.invoice_id == invoice_id,
                Payment.is_deleted == False
            ).order_by(Payment.payment_date.desc())
        )
        return list(result.scalars().all())

    def get_total_paid(self, invoice_id: str) -> float:
        result = self._session.execute(
            select(func.coalesce(func.sum(Payment.amount), 0.0)).where(
                Payment.invoice_id == invoice_id,
                Payment.is_deleted == False
            )
        )
        return float(result.scalar() or 0.0)

    def record_for_invoice(self, invoice: Invoice, payment: Payment) -> Payment:
        """Persist a payment and its invoice balance/status in one transaction."""
        try:
            self._session.add(payment)
            invoice.amount_paid = min(
                float(invoice.grand_total or 0.0),
                float(invoice.amount_paid or 0.0) + float(payment.amount or 0.0),
            )
            invoice.balance_due = max(float(invoice.grand_total or 0.0) - invoice.amount_paid, 0.0)
            invoice.status = (
                InvoiceStatus.PAID if invoice.balance_due <= 0
                else InvoiceStatus.PARTIALLY_PAID
            )
            invoice.bump_version()
            self._session.commit()
            self._session.refresh(payment)
            self._session.refresh(invoice)
            return payment
        except Exception:
            self._session.rollback()
            raise

    def get_by_company(
        self,
        company_id: str,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
        page: int = 1,
        per_page: int = 50
    ) -> dict:
        stmt = select(Payment).where(
            Payment.company_id == company_id,
            Payment.is_deleted == False
        )
        if date_from:
            stmt = stmt.where(Payment.payment_date >= date_from)
        if date_to:
            stmt = stmt.where(Payment.payment_date <= date_to)

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = self._session.execute(count_stmt).scalar() or 0

        stmt = stmt.order_by(Payment.payment_date.desc())
        stmt = stmt.offset((page - 1) * per_page).limit(per_page)
        items = list(self._session.execute(stmt).scalars().all())

        return {
            "items": items,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": max(1, (total + per_page - 1) // per_page),
        }
