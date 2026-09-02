from sqlalchemy.orm import Session
"""
ZenithX ERP — Vendor Repository
"""

from typing import Optional
from app.database.session import DatabaseSession
from app.models.vendor import Vendor
from app.repositories.base_repository import BaseRepository

class VendorRepository(BaseRepository[Vendor]):
    """Repository for Vendor data access."""

    def __init__(self, session: Session) -> None:
        super().__init__(Vendor, session)

    def find_by_gstin(self, company_id: str, gstin: str) -> Optional[Vendor]:
        """Find a vendor by GSTIN within a specific company."""
        return self._find_one(
            Vendor.company_id == company_id,
            Vendor.gstin == gstin
        )

    def find_by_email(self, company_id: str, email: str) -> Optional[Vendor]:
        """Find a vendor by email within a specific company."""
        return self._find_one(
            Vendor.company_id == company_id,
            Vendor.email == email
        )
