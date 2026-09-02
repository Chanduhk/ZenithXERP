"""
Vinyas Smart ERP — Company Wizard Service
"""

import logging
from typing import Optional

from app.schemas.company import CompanyCreateRequest
from app.models.company import Company
from app.services.company_service import CompanyService
from app.services.storage_service import DocumentStorageService
from app.services.business_template_service import BusinessTemplateService
from app.core.exceptions import ValidationError

logger = logging.getLogger(__name__)


class CompanyWizardService:
    """Orchestrates the setup of a brand new company."""

    def __init__(
        self,
        company_service: CompanyService,
        storage_service: DocumentStorageService,
        template_service: BusinessTemplateService
    ):
        self._company_service = company_service
        self._storage_service = storage_service
        self._template_service = template_service

    def setup_new_company(self, user_id: str, req: CompanyCreateRequest) -> Company:
        """Execute the final step of the company wizard.
        
        This handles:
        1. Base Company Creation
        2. Linking the creating user as Admin for this company
        3. Seeding default roles/permissions (TODO)
        4. Creating the storage folder structure based on template
        """
        logger.info(f"Setting up new company: {req.name} with template {req.business_template}")
        
        # 1. Create the Company
        company = self._company_service.create_company(req)
        
        # 2. Link the current user as Admin (if a real user exists)
        if user_id != "system":
            is_first_company = self._company_service.user_company_count(user_id) == 0
            self._company_service.add_user_to_company(
                user_id=user_id,
                company_id=company.id,
                is_default=is_first_company,
                role_id=None
            )
        
        # 3. Apply template specific defaults (Invoice prefix already in req)
        self._template_service.apply_template(company.id, req.business_template)
        
        # 4. Initialize storage
        self._storage_service.initialize_company_storage(company.id, req.business_template)
        
        return company
