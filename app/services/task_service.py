from typing import List, Dict, Any, Optional

from app.core.exceptions import ValidationError, EntityNotFoundError
from app.models.project_task import ProjectTask, TaskDependency, TaskStatus
from app.repositories.task_repository import TaskRepository, TaskDependencyRepository

class TaskService:
    """Service for managing Project Tasks and scheduling logic."""
    
    def __init__(self, task_repo: TaskRepository, dep_repo: TaskDependencyRepository):
        self._task_repo = task_repo
        self._dep_repo = dep_repo
        
    def get_project_tasks(self, company_id: str, project_id: str) -> List[ProjectTask]:
        """Fetch all tasks for a given project."""
        return self._task_repo.get_tasks_for_project(company_id, project_id)
        
    def create_task(self, company_id: str, data: Dict[str, Any]) -> ProjectTask:
        """Create a new project task."""
        if not data.get("name"):
            raise ValidationError("Task name is required.")
        if not data.get("project_id"):
            raise ValidationError("project_id is required.")
            
        task = ProjectTask()
        task.update_from_dict(data)
        task.company_id = company_id
        
        # Ensure default status
        if not task.status:
            task.status = TaskStatus.TODO
            
        return self._task_repo.create(task)
        
    def update_task_status(self, company_id: str, task_id: str, new_status: TaskStatus) -> ProjectTask:
        """Update the status of a task and handle completion logic."""
        task = self._task_repo.get_by_id(task_id)
        if not task or task.company_id != company_id:
            raise EntityNotFoundError(f"Task {task_id} not found.")
            
        task.status = new_status
        if new_status == TaskStatus.DONE:
            task.completion_percentage = 100.0
            
        return self._task_repo.update(task)
        
    def add_dependency(self, company_id: str, predecessor_id: str, successor_id: str) -> TaskDependency:
        """Add a dependency between two tasks."""
        if predecessor_id == successor_id:
            raise ValidationError("A task cannot depend on itself.")
            
        # Verify both exist
        pred = self._task_repo.get_by_id(predecessor_id)
        succ = self._task_repo.get_by_id(successor_id)
        
        if not pred or pred.company_id != company_id:
            raise EntityNotFoundError("Predecessor task not found.")
        if not succ or succ.company_id != company_id:
            raise EntityNotFoundError("Successor task not found.")
            
        dep = TaskDependency()
        dep.company_id = company_id
        dep.predecessor_id = predecessor_id
        dep.successor_id = successor_id
        
        return self._dep_repo.create(dep)
