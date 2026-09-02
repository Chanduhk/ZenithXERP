from typing import List, Dict, Any, Optional
from datetime import date

from app.core.exceptions import ValidationError, EntityNotFoundError
from app.models.labor import LaborCategory, LaborLog
from app.repositories.labor_repository import LaborCategoryRepository, LaborLogRepository

class LaborService:
    """Service for managing labor categories and logging work hours/cost."""
    
    def __init__(self, category_repo: LaborCategoryRepository, log_repo: LaborLogRepository):
        self._category_repo = category_repo
        self._log_repo = log_repo
        
    def get_labor_categories(self, company_id: str) -> List[LaborCategory]:
        """Fetch all configured labor categories."""
        return self._category_repo.get_all(company_id=company_id)
        
    def create_labor_category(self, company_id: str, data: Dict[str, Any]) -> LaborCategory:
        """Create a new labor category."""
        if not data.get("name"):
            raise ValidationError("Labor category name is required.")
            
        category = LaborCategory()
        category.update_from_dict(data)
        category.company_id = company_id
        
        return self._category_repo.create(category)
        
    def log_labor(self, company_id: str, data: Dict[str, Any]) -> LaborLog:
        """Log labor worked and calculate total cost."""
        if not data.get("project_id"):
            raise ValidationError("project_id is required.")
        if not data.get("labor_category_id"):
            raise ValidationError("labor_category_id is required.")
        if not data.get("log_date"):
            raise ValidationError("log_date is required.")
            
        # Verify category exists
        category = self._category_repo.get_by_id(data["labor_category_id"])
        if not category or category.company_id != company_id:
            raise EntityNotFoundError("Labor Category not found.")
            
        log = LaborLog()
        log.update_from_dict(data)
        log.company_id = company_id
        
        # Determine rate
        if not log.rate_applied:
            log.rate_applied = category.default_hourly_rate
            
        # Calculate cost
        log.total_cost = log.hours_worked * log.rate_applied * log.workers_count
        
        return self._log_repo.create(log)
        
    def get_project_labor_cost(self, company_id: str, project_id: str) -> float:
        """Get the total aggregated labor cost for a project."""
        return self._log_repo.get_total_labor_cost_for_project(company_id, project_id)
