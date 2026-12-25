"""
ZenithX ERP — Invoice Repository
"""

from typing import List, Optional
from datetime import date
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import select, func, or_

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

    def get_next_sequence(self, company_id: str, prefix: str, doc_date: Optional[date | str] = None) -> int:
        """Get the next invoice sequence number for auto-numbering.

        Queries invoices matching the prefix specifically for the given
        company_id to ensure that each company has its own isolated sequence.
        Supports sequence continuity across all 5 supported formats and legacy formats.
        """
        from app.utils.document_number import calculate_next_sequence, resolve_financial_years

        # Extract base prefix and optional target FY if prefix was passed like "INV/2026-27"
        if "/" in prefix:
            parts = prefix.split("/")
            base_prefix = parts[0]
            target_fy = parts[1] if len(parts) > 1 else None
        else:
            base_prefix = prefix
            target_fy = None

        invoices = self._session.execute(
            select(Invoice.invoice_number).where(
                Invoice.company_id == company_id,
                or_(
                    Invoice.invoice_number.like(f"{base_prefix}/%"),
                    Invoice.invoice_number.like(f"{base_prefix}-%"),
                    Invoice.invoice_number.like(f"{base_prefix}_%"),
                )
            )
        ).scalars().all()

        if target_fy:
            if len(target_fy) == 5 and "-" in target_fy:
                tfy_short = target_fy
                tfy_full = f"20{target_fy}"
            else:
                tfy_full = target_fy
                tfy_short = f"{target_fy[:4][-2:]}-{target_fy[-2:]}"
        else:
            tfy_full, tfy_short = resolve_financial_years(doc_date)

        next_seq = calculate_next_sequence(
            existing_numbers=invoices,
            prefix=base_prefix,
            target_fy_full=tfy_full,
            target_fy_short=tfy_short,
            doc_date=doc_date,
        )

        import logging
        _log = logging.getLogger("app.repositories.invoice")
        _log.info(
            "INVOICE SEQUENCE FORENSIC | company_id=%s | prefix=%s | "
            "existing_numbers=%s | next_sequence=%d",
            company_id, prefix, invoices, next_seq,
        )
        return next_seq


