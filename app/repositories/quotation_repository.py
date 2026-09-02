"""
ZenithX ERP — Quotation Repository
"""
from typing import Optional, List
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from app.repositories.base_repository import BaseRepository
from app.models.quotation import Quotation
from app.models.quotation_room import QuotationRoom
from app.database.session import DatabaseSession

class QuotationRepository(BaseRepository[Quotation]):
    """Repository for Quotation entities."""
    
    def __init__(self, session: Session):
        super().__init__(Quotation, session)

    def get_quotation_with_details(self, quotation_id: str) -> Optional[Quotation]:
        """Fetch a quotation along with its rooms and line items."""
        return self._session.query(Quotation)\
            .options(
                joinedload(Quotation.rooms)
                .joinedload(QuotationRoom.line_items)
            )\
            .filter(Quotation.id == quotation_id, Quotation.is_deleted == False)\
            .first()

    def get_by_document_number(self, company_id: str, document_number: str) -> Optional[Quotation]:
        """Find a quotation by its unique document number within a company."""
        return self._find_one(
            Quotation.company_id == company_id,
            Quotation.document_number == document_number
        )

    def get_quotations(self, company_id: str) -> List[Quotation]:
        return list(self._session.execute(
            select(Quotation)
            .options(joinedload(Quotation.customer))
            .where(Quotation.company_id == company_id, Quotation.is_deleted == False)
            .order_by(Quotation.document_date.desc(), Quotation.document_number.desc())
        ).unique().scalars().all())
