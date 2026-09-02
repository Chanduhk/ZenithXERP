"""
ZenithX ERP — Site Repository
"""

from typing import Optional, List
from sqlalchemy.orm import Session, joinedload
from app.repositories.base_repository import BaseRepository
from app.models.project_site import ProjectSite
from app.database.session import DatabaseSession

class SiteRepository(BaseRepository[ProjectSite]):
    """Repository for ProjectSite entities."""
    
    def __init__(self, session: Session):
        super().__init__(ProjectSite, session)

    def get_site_with_details(self, site_id: str) -> Optional[ProjectSite]:
        """Fetch a site along with its customer and manager."""
        return self._session.query(ProjectSite)\
            .options(
                joinedload(ProjectSite.customer),
                joinedload(ProjectSite.manager)
            )\
            .filter(ProjectSite.id == site_id)\
            .first()

    def get_by_site_code(self, company_id: str, site_code: str) -> Optional[ProjectSite]:
        """Find a site by its unique code within a company."""
        return self.find_one(company_id=company_id, site_code=site_code)
