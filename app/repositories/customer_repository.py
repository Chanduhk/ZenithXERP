from sqlalchemy.orm import Session
"""
ZenithX ERP — Customer Repository
"""

from typing import Optional
from app.database.session import DatabaseSession
from app.models.customer import Customer
from app.repositories.base_repository import BaseRepository

class CustomerRepository(BaseRepository[Customer]):
    """Repository for Customer data access."""

    def __init__(self, session: Session) -> None:
        super().__init__(Customer, session)

    def find_by_gstin(self, company_id: str, gstin: str) -> Optional[Customer]:
        """Find a customer by GSTIN within a specific company."""
        return self._find_one(
            Customer.company_id == company_id,
            Customer.gstin == gstin
        )

    def find_by_email(self, company_id: str, email: str) -> Optional[Customer]:
        """Find a customer by email within a specific company."""
        return self._find_one(
            Customer.company_id == company_id,
            Customer.email == email
        )
