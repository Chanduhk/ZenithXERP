from sqlalchemy.orm import Session
from typing import List
from sqlalchemy import select, func

from app.database.session import DatabaseSession
from app.repositories.base_repository import BaseRepository
from app.models.labor import LaborCategory, LaborLog

class LaborCategoryRepository(BaseRepository[LaborCategory]):
    """Repository for Labor Categories."""
    
    def __init__(self, session: Session):
        super().__init__(LaborCategory, session)

class LaborLogRepository(BaseRepository[LaborLog]):
    """Repository for Labor Logs."""
    
    def __init__(self, session: Session):
        super().__init__(LaborLog, session)
        
    def get_logs_for_project(self, company_id: str, project_id: str) -> List[LaborLog]:
        """Fetch all labor logs for a given project."""
        stmt = (
            select(LaborLog)
            .where(
                LaborLog.company_id == company_id,
                LaborLog.project_id == project_id,
                LaborLog.is_deleted == False
            )
            .order_by(LaborLog.log_date.desc())
            )
        return list(self._session.execute(stmt).scalars().all())

    def get_total_labor_cost_for_project(self, company_id: str, project_id: str) -> float:
        """Calculate the total labor cost logged for a project."""
        stmt = (
            select(func.sum(LaborLog.total_cost))
            .where(
                LaborLog.company_id == company_id,
                LaborLog.project_id == project_id,
                LaborLog.is_deleted == False
            )
            )
        result = self._session.execute(stmt).scalar()
        return float(result) if result else 0.0
