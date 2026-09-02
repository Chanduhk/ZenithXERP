"""
ZenithX ERP — Returns Repository

Dedicated repository layer for SalesReturn and VendorReturn.
Follows the same BaseRepository pattern as InvoiceRepository and VendorBill.
"""

from typing import List, Optional
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import select

from app.models.invoice import SalesReturn, SalesReturnItem
from app.models.inventory import VendorReturn, VendorReturnItem
from app.repositories.base_repository import BaseRepository

import logging

logger = logging.getLogger(__name__)


class SalesReturnRepository(BaseRepository[SalesReturn]):
    """Repository for SalesReturn CRUD and queries."""

    def __init__(self, session: Session):
        super().__init__(SalesReturn, session)

    def get_with_details(self, return_id: str) -> Optional[SalesReturn]:
        """Load a SalesReturn with all relationships for API responses."""
        return self._session.execute(
            select(SalesReturn)
            .options(
                selectinload(SalesReturn.items).selectinload(SalesReturnItem.product),
                selectinload(SalesReturn.customer),
                selectinload(SalesReturn.invoice),
            )
            .where(SalesReturn.id == return_id, SalesReturn.is_deleted == False)
        ).scalar_one_or_none()

    def get_all_for_company(
        self,
        company_id: str,
        customer_id: Optional[str] = None,
        invoice_id: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[SalesReturn]:
        """Paginated list with optional filters."""
        stmt = (
            select(SalesReturn)
            .options(
                selectinload(SalesReturn.items).selectinload(SalesReturnItem.product),
                selectinload(SalesReturn.customer),
                selectinload(SalesReturn.invoice),
            )
            .where(SalesReturn.company_id == company_id, SalesReturn.is_deleted == False)
            .order_by(SalesReturn.return_date.desc())
        )
        if customer_id:
            stmt = stmt.where(SalesReturn.customer_id == customer_id)
        if invoice_id:
            stmt = stmt.where(SalesReturn.invoice_id == invoice_id)
        if search:
            stmt = stmt.where(SalesReturn.return_number.ilike(f"%{search}%"))
        return list(self._session.execute(stmt).unique().scalars().all())

    def get_non_cancelled_for_invoice(self, company_id: str, invoice_id: str) -> List[SalesReturn]:
        """Return all non-cancelled returns for a given invoice (for qty validation)."""
        stmt = (
            select(SalesReturn)
            .options(selectinload(SalesReturn.items))
            .where(
                SalesReturn.company_id == company_id,
                SalesReturn.invoice_id == invoice_id,
                SalesReturn.status != "cancelled",
                SalesReturn.is_deleted == False,
            )
        )
        return list(self._session.execute(stmt).unique().scalars().all())

    def flush_and_commit(self, entity: SalesReturn) -> SalesReturn:
        """Persist entity with flush then commit, rolling back on error."""
        try:
            self._session.add(entity)
            self._session.flush()
            self._session.commit()
            self._session.refresh(entity)
        except Exception:
            self._session.rollback()
            raise
        return entity

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()


class VendorReturnRepository(BaseRepository[VendorReturn]):
    """Repository for VendorReturn CRUD and queries."""

    def __init__(self, session: Session):
        super().__init__(VendorReturn, session)

    def get_with_details(self, return_id: str) -> Optional[VendorReturn]:
        """Load a VendorReturn with all relationships for API responses."""
        return self._session.execute(
            select(VendorReturn)
            .options(
                selectinload(VendorReturn.items).selectinload(VendorReturnItem.product),
                selectinload(VendorReturn.vendor),
                selectinload(VendorReturn.vendor_bill),
            )
            .where(VendorReturn.id == return_id, VendorReturn.is_deleted == False)
        ).scalar_one_or_none()

    def get_all_for_company(
        self,
        company_id: str,
        vendor_id: Optional[str] = None,
        vendor_bill_id: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[VendorReturn]:
        """List with optional filters."""
        stmt = (
            select(VendorReturn)
            .options(
                selectinload(VendorReturn.items).selectinload(VendorReturnItem.product),
                selectinload(VendorReturn.vendor),
                selectinload(VendorReturn.vendor_bill),
            )
            .where(VendorReturn.company_id == company_id, VendorReturn.is_deleted == False)
            .order_by(VendorReturn.return_date.desc())
        )
        if vendor_id:
            stmt = stmt.where(VendorReturn.vendor_id == vendor_id)
        if vendor_bill_id:
            stmt = stmt.where(VendorReturn.vendor_bill_id == vendor_bill_id)
        if search:
            stmt = stmt.where(VendorReturn.return_number.ilike(f"%{search}%"))
        return list(self._session.execute(stmt).unique().scalars().all())

    def get_non_cancelled_for_bill(self, company_id: str, vendor_bill_id: str) -> List[VendorReturn]:
        """Return all non-cancelled returns for a given vendor bill (for qty validation)."""
        stmt = (
            select(VendorReturn)
            .options(selectinload(VendorReturn.items))
            .where(
                VendorReturn.company_id == company_id,
                VendorReturn.vendor_bill_id == vendor_bill_id,
                VendorReturn.status != "cancelled",
                VendorReturn.is_deleted == False,
            )
        )
        return list(self._session.execute(stmt).unique().scalars().all())

    def flush_and_commit(self, entity: VendorReturn) -> VendorReturn:
        """Persist entity with flush then commit, rolling back on error."""
        try:
            self._session.add(entity)
            self._session.flush()
            self._session.commit()
            self._session.refresh(entity)
        except Exception:
            self._session.rollback()
            raise
        return entity

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()
