"""
ZenithX ERP — Project Repository
"""

from typing import Optional, List
from sqlalchemy.orm import Session, joinedload
from app.repositories.base_repository import BaseRepository
from app.models.project import Project
from app.database.session import DatabaseSession

class ProjectRepository(BaseRepository[Project]):
    """Repository for Project entities."""
    
    def __init__(self, session: Session):
        super().__init__(Project, session)

    def get_project_with_details(self, project_id: str) -> Optional[Project]:
        """Fetch a project along with its site and current stage."""
        return self._session.query(Project)\
            .options(
                joinedload(Project.site),
                joinedload(Project.current_stage),
                joinedload(Project.customer)
            )\
            .filter(Project.id == project_id)\
            .first()

    def get_by_project_code(self, company_id: str, project_code: str) -> Optional[Project]:
        """Find a project by its unique code within a company."""
        return self.find_one(company_id=company_id, project_code=project_code)
