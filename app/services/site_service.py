"""
ZenithX ERP — Site Service
"""

from typing import Optional, List, Dict, Any
from app.repositories.site_repository import SiteRepository
from app.models.project_site import ProjectSite
from app.core.exceptions import EntityNotFoundError, ValidationError

class SiteService:
    """Business logic for managing Project Sites."""

    def __init__(self, site_repo: SiteRepository):
        self._site_repo = site_repo

    def create_site(self, company_id: str, site_data: Dict[str, Any]) -> ProjectSite:
        """Create a new project site."""
        if not site_data.get("site_code"):
            raise ValidationError("site_code is required")
        if not site_data.get("name"):
            raise ValidationError("name is required")
        if not site_data.get("customer_id"):
            raise ValidationError("customer_id is required")

        existing_site = self._site_repo.get_by_site_code(company_id, site_data["site_code"])
        if existing_site:
            raise ValidationError(f"Site with code {site_data['site_code']} already exists.")

        site = ProjectSite(company_id=company_id)
        site.update_from_dict(site_data)
        
        return self._site_repo.create(site)

    def get_site(self, company_id: str, site_id: str) -> ProjectSite:
        """Fetch a site by ID, ensuring it belongs to the company."""
        site = self._site_repo.get_site_with_details(site_id)
        if not site or site.company_id != company_id:
            raise EntityNotFoundError(f"Site with ID {site_id} not found.")
        return site
