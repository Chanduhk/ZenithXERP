from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database.session import DatabaseSession
from app.repositories.base_repository import BaseRepository
from app.models.project_task import ProjectTask, TaskDependency

class TaskRepository(BaseRepository[ProjectTask]):
    """Repository for Project Tasks."""
    
    def __init__(self, session: Session):
        super().__init__(ProjectTask, session)
        
    def get_tasks_for_project(self, company_id: str, project_id: str) -> List[ProjectTask]:
        """Fetch all tasks for a project, including stage and assignees."""
        stmt = (
            select(ProjectTask)
            .where(
                ProjectTask.company_id == company_id,
                ProjectTask.project_id == project_id,
                ProjectTask.is_deleted == False
            )
            .options(
                joinedload(ProjectTask.stage),
                joinedload(ProjectTask.assignee)
            )
            .order_by(ProjectTask.start_date.nulls_last())
            )
        return list(self._session.execute(stmt).scalars().all())

class TaskDependencyRepository(BaseRepository[TaskDependency]):
    """Repository for Task Dependencies."""
    
    def __init__(self, session: Session):
        super().__init__(TaskDependency, session)
        
    def get_dependencies_for_project(self, company_id: str, project_id: str) -> List[TaskDependency]:
        """Fetch all dependencies for tasks within a given project."""
        stmt = (
            select(TaskDependency)
            .join(ProjectTask, TaskDependency.predecessor_id == ProjectTask.id)
            .where(
                TaskDependency.company_id == company_id,
                ProjectTask.project_id == project_id,
                TaskDependency.is_deleted == False
            )
            )
        return list(self._session.execute(stmt).scalars().all())
