"""
ZenithX ERP — API User Repository
"""

from typing import Optional
from datetime import datetime

from sqlalchemy.orm import Session
from sqlalchemy.exc import NoResultFound

from app.models.api_user import ApiUser, ApiUserCompanyAccess
from app.models.company import Company
from app.repositories.base_repository import BaseRepository


class ApiUserRepository(BaseRepository[ApiUser]):
    """Repository for managing API Users and their company access."""

    def __init__(self, session: Session):
        super().__init__(ApiUser, session)

    def find_by_username(self, username: str) -> Optional[ApiUser]:
        """Find an active API user by username."""
        try:
            return self._session.query(ApiUser).filter_by(
                username=username, is_active=True
            ).one()
        except NoResultFound:
            return None

    def find_by_email(self, email: str) -> Optional[ApiUser]:
        """Find an active API user by email."""
        try:
            return self._session.query(ApiUser).filter_by(
                email=email, is_active=True
            ).one()
        except NoResultFound:
            return None

    def get_authorized_companies(self, api_user_id: str) -> list[Company]:
        """Get all companies the API user is authorized to access."""
        return (
            self._session.query(Company)
            .join(ApiUserCompanyAccess, Company.id == ApiUserCompanyAccess.company_id)
            .filter(ApiUserCompanyAccess.api_user_id == api_user_id)
            .filter(Company.is_active == True)
            .all()
        )

    def grant_company_access(self, api_user_id: str, company_id: str) -> None:
        """Grant an API user access to a company."""
        access = ApiUserCompanyAccess(
            api_user_id=api_user_id,
            company_id=company_id
        )
        self._session.add(access)
        self._session.commit()

    def has_company_access(self, api_user_id: str, company_id: str) -> bool:
        """Check if an API user has access to a specific company."""
        try:
            self._session.query(ApiUserCompanyAccess).filter_by(
                api_user_id=api_user_id,
                company_id=company_id
            ).one()
            return True
        except NoResultFound:
            return False

