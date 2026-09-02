"""
ZenithX ERP — Company Service
"""

import json
from typing import Optional
from sqlalchemy.exc import IntegrityError
import logging

from app.models.company import Company
from app.repositories.company_repository import CompanyRepository
from app.schemas.company import CompanyCreateRequest, CompanyUpdateRequest
from app.core.exceptions import ValidationError, EntityNotFoundError

logger = logging.getLogger(__name__)

class CompanyService:
    """Business logic for Company management."""

    def __init__(self, company_repo: CompanyRepository):
        self._company_repo = company_repo

    def get_user_companies(self, user_id: str) -> list[Company]:
        """Get all active companies available to the given user."""
        return self._company_repo.get_user_companies(user_id)

    def get_active_companies(self) -> list[Company]:
        """Get all active non-deleted companies for direct-open desktop mode."""
        return self._company_repo.get_active_companies()

    def get_user_default_company(self, user_id: str) -> Optional[Company]:
        """Get the user's designated default company."""
        return self._company_repo.get_user_default_company(user_id)

    def get_company(self, company_id: str) -> Optional[Company]:
        """Get a company by ID."""
        company = self._company_repo.get_by_id(company_id)
        if not company:
            raise EntityNotFoundError("Company", company_id)
        return company

    def user_company_count(self, user_id: str) -> int:
        """Get the count of companies a user has access to."""
        return self._company_repo.user_company_count(user_id)

    def create_company(self, req: CompanyCreateRequest) -> Company:
        """Create a new company record."""
        # Check if company with exact name or GSTIN already exists
        if req.gstin and self._company_repo.find_by_gstin(req.gstin):
            raise ValidationError(f"A company with GSTIN {req.gstin} already exists.")
            
        data = req.model_dump()
        business_template = data.pop("business_template", None)
        active_financial_year = data.pop("active_financial_year", None)
        if not data.get("tax_settings"):
            data["tax_settings"] = json.dumps(
                {
                    "business_template": business_template,
                    "profile_incomplete_sections": [],
                }
            )
        company = Company(**data)
        
        try:
            return self._company_repo.create(company)
        except IntegrityError as e:
            logger.error(f"Failed to create company: {e}")
            raise ValidationError("A company with this name or GSTIN already exists.")

    def update_company(self, company_id: str, req: CompanyUpdateRequest) -> Company:
        """Update an existing company."""
        company = self._company_repo.get_by_id(company_id)
        if not company:
            raise EntityNotFoundError("Company", company_id)
            
        if req.gstin and req.gstin != company.gstin:
            if self._company_repo.find_by_gstin(req.gstin):
                raise ValidationError(f"A company with GSTIN {req.gstin} already exists.")

        update_data = req.model_dump(exclude_unset=True)
        business_template = update_data.pop("business_template", None)
        active_financial_year = update_data.pop("active_financial_year", None)
        if business_template:
            existing = {}
            if company.tax_settings:
                try:
                    existing = json.loads(company.tax_settings)
                except json.JSONDecodeError:
                    existing = {}
            existing["business_template"] = business_template
            update_data["tax_settings"] = json.dumps(existing)
        for key, value in update_data.items():
            setattr(company, key, value)
            
        updated = self._company_repo.update(company)
        self._company_repo._session.expunge(updated)
        return updated

    def soft_delete_company(self, company_id: str) -> bool:
        """Soft delete a company."""
        company = self._company_repo.get_by_id(company_id)
        if not company:
            raise EntityNotFoundError("Company", company_id)
            
        return self._company_repo.soft_delete(company_id)

    def hard_delete_company(self, company_id: str) -> None:
        """Permanently delete a company."""
        company = self._company_repo.get_by_id(company_id)
        if not company:
            raise EntityNotFoundError("Company", company_id)
            
        import os
        if company.logo_path and os.path.exists(company.logo_path):
            try:
                os.remove(company.logo_path)
            except Exception as e:
                logger.error(f"Failed to delete logo file {company.logo_path}: {e}")
                
        self._company_repo.hard_delete_company(company_id)

    def add_user_to_company(self, user_id: str, company_id: str, is_default: bool = False, role_id: Optional[str] = None):
        """Link a user to a company."""
        return self._company_repo.add_user_to_company(user_id, company_id, is_default, role_id)
