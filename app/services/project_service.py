"""
ZenithX ERP — Project Service
"""

from typing import Optional, List, Dict, Any
from app.repositories.project_repository import ProjectRepository
from app.repositories.site_repository import SiteRepository
from app.models.project import Project, ProjectStatus
from app.core.exceptions import EntityNotFoundError, ValidationError

class ProjectService:
    """Business logic for managing Projects."""

    def __init__(self, project_repo: ProjectRepository, site_repo: SiteRepository):
        self._project_repo = project_repo
        self._site_repo = site_repo

    def create_project(self, company_id: str, project_data: Dict[str, Any]) -> Project:
        """Create a new project."""
        if not project_data.get("project_code"):
            raise ValidationError("project_code is required")
        if not project_data.get("name"):
            raise ValidationError("name is required")
        if not project_data.get("customer_id"):
            raise ValidationError("customer_id is required")

        existing_project = self._project_repo.get_by_project_code(company_id, project_data["project_code"])
        if existing_project:
            raise ValidationError(f"Project with code {project_data['project_code']} already exists.")

        project = Project(company_id=company_id)
        project.update_from_dict(project_data)
        
        # Ensure default status if not provided
        if not project.status:
            project.status = ProjectStatus.PLANNING
            
        return self._project_repo.create(project)

    def get_project(self, company_id: str, project_id: str) -> Project:
        """Fetch a project by ID, ensuring it belongs to the company."""
        project = self._project_repo.get_project_with_details(project_id)
        if not project or project.company_id != company_id:
            raise EntityNotFoundError(f"Project with ID {project_id} not found.")
        return project
