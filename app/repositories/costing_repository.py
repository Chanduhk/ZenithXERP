"""
ZenithX ERP — Cost Repository
"""

from typing import List
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.database.base_entity import BaseEntity
from app.models.project_costing import ProjectCost
from app.core.exceptions import EntityNotFoundError

class CostRepository:
    """Repository for managing project costs."""
    
    def __init__(self, session: Session):
        self._session = session
        
    def create(self, cost: ProjectCost) -> ProjectCost:
        self._session.add(cost)
        self._session.commit()
        self._session.refresh(cost)
        return cost
        
    def get_by_id(self, cost_id: str) -> ProjectCost:
        cost = self._session.execute(
            select(ProjectCost).where(
                ProjectCost.id == cost_id,
                ProjectCost.is_deleted == False
            )
        ).scalar_one_or_none()
        
        if not cost:
            raise EntityNotFoundError(f"Project cost '{cost_id}' not found.")
        return cost
        
    def get_by_project(self, company_id: str, project_id: str) -> List[ProjectCost]:
        return list(self._session.execute(
            select(ProjectCost).where(
                ProjectCost.company_id == company_id,
                ProjectCost.project_id == project_id,
                ProjectCost.is_deleted == False
            ).order_by(ProjectCost.date_incurred.desc())
        ).scalars().all())
        
    def get_total_cost_by_project(self, company_id: str, project_id: str) -> float:
        costs = self.get_by_project(company_id, project_id)
        return sum(c.amount for c in costs)
        
    def delete(self, cost_id: str) -> None:
        cost = self.get_by_id(cost_id)
        cost.is_deleted = True
        self._session.commit()
