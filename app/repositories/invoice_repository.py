"""
ZenithX ERP — Invoice Repository
"""

from typing import List, Optional
from datetime import date
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import select, func

from app.models.invoice import Invoice, InvoiceStatus, InvoiceType
from app.repositories.base_repository import BaseRepository
from app.database.session import DatabaseSession


class InvoiceRepository(BaseRepository[Invoice]):
    """Repository for Invoice CRUD and queries."""

    def __init__(self, session: Session):
        super().__init__(Invoice, session)

    def get_by_number(self, invoice_number: str) -> Optional[Invoice]:
        return self._session.execute(
            select(Invoice).where(
                Invoice.invoice_number == invoice_number,
                Invoice.is_deleted == False
            )
        ).scalar_one_or_none()

    def get_for_print(self, invoice_id: str) -> Optional[Invoice]:
        """Load an invoice with all relationships required by PDF/print output."""
        return self._session.execute(
            select(Invoice)
            .options(
                selectinload(Invoice.customer),
                selectinload(Invoice.items),
                selectinload(Invoice.payments),
            )
            .where(
                Invoice.id == invoice_id,
                Invoice.is_deleted == False,
            )
        ).scalar_one_or_none()

    def get_all(
        self,
        company_id: str,
        invoice_type: Optional[InvoiceType] = None,
        invoice_types: Optional[List[InvoiceType]] = None,
        status: Optional[InvoiceStatus] = None,
        customer_id: Optional[str] = None,
        project_id: Optional[str] = None,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
        search_term: Optional[str] = None,
        page: int = 1,
        per_page: int = 50
    ) -> dict:
        stmt = select(Invoice).options(selectinload(Invoice.customer)).where(
            Invoice.company_id == company_id,
            Invoice.is_deleted == False
        )

        if invoice_type:
            stmt = stmt.where(Invoice.invoice_type == invoice_type)
        if invoice_types:
            stmt = stmt.where(Invoice.invoice_type.in_(invoice_types))
        if status:
            stmt = stmt.where(Invoice.status == status)
        if customer_id:
            stmt = stmt.where(Invoice.customer_id == customer_id)
        if project_id:
            stmt = stmt.where(Invoice.project_id == project_id)
        if date_from:
            stmt = stmt.where(Invoice.invoice_date >= date_from)
        if date_to:
            stmt = stmt.where(Invoice.invoice_date <= date_to)
        if search_term:
            stmt = stmt.where(Invoice.invoice_number.ilike(f"%{search_term}%"))

        # Count
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = self._session.execute(count_stmt).scalar() or 0

        # Paginate
        stmt = stmt.order_by(Invoice.invoice_date.desc())
        stmt = stmt.offset((page - 1) * per_page).limit(per_page)

        items = list(self._session.execute(stmt).scalars().all())

        return {
            "items": items,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": max(1, (total + per_page - 1) // per_page),
        }

    def get_next_sequence(self, company_id: str, prefix: str) -> int:
        """Get the next invoice sequence number for auto-numbering.

        Queries invoices matching the prefix specifically for the given
        company_id to ensure that each company has its own isolated sequence.
        """
        invoices = self._session.execute(
            select(Invoice.invoice_number).where(
                Invoice.company_id == company_id,
                Invoice.invoice_number.like(f"{prefix}/%")
            )
        ).scalars().all()

        max_seq = 0
        for num in invoices:
            parts = num.split('/')
            if len(parts) >= 3:
                try:
                    seq = int(parts[-1])
                    if seq > max_seq:
                        max_seq = seq
                except ValueError:
                    pass

        import logging
        _log = logging.getLogger("app.repositories.invoice")
        _log.info(
            "INVOICE SEQUENCE FORENSIC | company_id=%s | prefix=%s | "
            "existing_numbers=%s | max_sequence=%d | next_sequence=%d",
            company_id, prefix, invoices, max_seq, max_seq + 1,
        )
        return max_seq + 1


