"""
ZenithX ERP — Costing Service
"""

from typing import List
from datetime import date
from app.repositories.costing_repository import CostRepository
from app.models.project_costing import ProjectCost
from app.core.exceptions import ValidationError

class CostingService:
    """Service for managing project costs and profitability."""
    
    def __init__(self, cost_repo: CostRepository):
        self._cost_repo = cost_repo
        
    def add_cost(self, company_id: str, data: dict) -> ProjectCost:
        if not data.get("project_id"):
            raise ValidationError("project_id is required")
        if not data.get("category"):
            raise ValidationError("category is required")
        if data.get("amount") is None or data.get("amount") < 0:
            raise ValidationError("amount must be a positive number")
        
        cost = ProjectCost()
        cost.company_id = company_id
        cost.project_id = data["project_id"]
        cost.category = data["category"]
        cost.amount = data["amount"]
        cost.date_incurred = data.get("date_incurred", date.today())
        cost.vendor_name = data.get("vendor_name")
        cost.invoice_number = data.get("invoice_number")
        cost.description = data.get("description")
        
        return self._cost_repo.create(cost)
        
    def get_project_costs(self, company_id: str, project_id: str) -> List[ProjectCost]:
        return self._cost_repo.get_by_project(company_id, project_id)
        
    def calculate_project_profitability(self, company_id: str, project_id: str, expected_revenue: float) -> dict:
        """
        Calculates basic profitability.
        Returns a dict with actual_cost, expected_revenue, profit_margin.
        """
        actual_cost = self._cost_repo.get_total_cost_by_project(company_id, project_id)
        profit = expected_revenue - actual_cost
        margin = (profit / expected_revenue * 100) if expected_revenue > 0 else 0.0
        
        return {
            "actual_cost": actual_cost,
            "expected_revenue": expected_revenue,
            "profit": profit,
            "margin_percentage": margin
        }
        
    def delete_cost(self, cost_id: str) -> None:
        self._cost_repo.delete(cost_id)
