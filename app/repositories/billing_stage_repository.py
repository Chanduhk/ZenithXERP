"""
ZenithX ERP — Billing Stage Repository
"""

from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.invoice import BillingStage


class BillingStageRepository:
    """Repository for project billing stages."""

    def __init__(self, session: Session):
        self._session = session

    def create(self, stage: BillingStage) -> BillingStage:
        self._session.add(stage)
        self._session.commit()
        self._session.refresh(stage)
        return stage

    def update(self, stage: BillingStage) -> BillingStage:
        self._session.commit()
        self._session.refresh(stage)
        return stage

    def get_by_id(self, stage_id: str) -> Optional[BillingStage]:
        return self._session.get(BillingStage, stage_id)

    def get_by_project(self, project_id: str) -> List[BillingStage]:
        result = self._session.execute(
            select(BillingStage).where(
                BillingStage.project_id == project_id,
                BillingStage.is_deleted == False
            ).order_by(BillingStage.sort_order)
        )
        return list(result.scalars().all())

    def delete_by_project(self, project_id: str) -> None:
        stages = self.get_by_project(project_id)
        for stage in stages:
            stage.is_deleted = True
        self._session.commit()
