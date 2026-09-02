from typing import Annotated
from fastapi import APIRouter, Depends

from app.api.dependencies import get_container, get_company_context
from app.api.schemas.dashboard import DashboardMetricsResponse
from app.core.di_container import DIContainer
from app.services.dashboard_service import DashboardService

router = APIRouter(tags=["Dashboard"])

@router.get("/metrics", response_model=DashboardMetricsResponse)
def get_dashboard_metrics(
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """Get dashboard metrics for the currently selected company."""
    dashboard_service = container.resolve(DashboardService)
    metrics = dashboard_service.get_company_metrics(company_id)
    return dashboard_service.as_dict(metrics)
