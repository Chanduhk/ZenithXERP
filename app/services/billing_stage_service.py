"""
ZenithX ERP — Billing Stage Service
"""

from typing import List, Dict, Any
from app.core.exceptions import ValidationError, EntityNotFoundError
from app.models.invoice import BillingStage, BillingStageStatus
from app.repositories.billing_stage_repository import BillingStageRepository
from app.repositories.base_repository import BaseRepository
from app.models.project import Project


class BillingStageService:
    """Business logic for project stage-wise billing."""

    def __init__(
        self,
        stage_repo: BillingStageRepository,
        project_repo: BaseRepository[Project]
    ):
        self._repo = stage_repo
        self._project_repo = project_repo

    def create_default_stages(self, company_id: str, project_id: str, budget: float) -> List[BillingStage]:
        """
        Create the default billing stages for a new project.
        Advance (10%), Material (30%), Work (40%), Handover (20%).
        """
        project = self._project_repo.get_by_id(project_id)
        if not project:
            raise EntityNotFoundError("Project", project_id)

        # Clear existing stages
        self._repo.delete_by_project(project_id)

        templates = [
            {"name": "Advance Payment", "percentage": 10.0},
            {"name": "Material Supply", "percentage": 30.0},
            {"name": "Work Completion", "percentage": 40.0},
            {"name": "Final Handover", "percentage": 20.0},
        ]

        created = []
        for i, t in enumerate(templates):
            amount = budget * (t["percentage"] / 100.0)
            stage = BillingStage(
                company_id=company_id,
                project_id=project_id,
                name=t["name"],
                percentage=t["percentage"],
                amount=amount,
                sort_order=i
            )
            created.append(self._repo.create(stage))

        return created

    def update_stages(self, project_id: str, stages_data: List[Dict[str, Any]]) -> List[BillingStage]:
        """Update billing stages (must sum to 100%)."""
        total_percent = sum(float(s.get("percentage", 0.0)) for s in stages_data)
        if abs(total_percent - 100.0) > 0.01:
            raise ValidationError(f"Billing stages must sum to exactly 100% (currently {total_percent}%).")

        project = self._project_repo.get_by_id(project_id)
        
        self._repo.delete_by_project(project_id)
        
        created = []
        for i, data in enumerate(stages_data):
            amount = project.budget * (float(data.get("percentage", 0.0)) / 100.0)
            stage = BillingStage(
                company_id=project.company_id,
                project_id=project_id,
                name=data.get("name"),
                percentage=float(data.get("percentage", 0.0)),
                amount=amount,
                sort_order=i
            )
            created.append(self._repo.create(stage))

        return created

    def link_invoice(self, stage_id: str, invoice_id: str) -> BillingStage:
        """Link a generated invoice to a billing stage."""
        stage = self._repo.get_by_id(stage_id)
        if not stage:
            raise EntityNotFoundError("BillingStage", stage_id)

        stage.invoice_id = invoice_id
        stage.status = BillingStageStatus.INVOICED
        return self._repo.update(stage)
