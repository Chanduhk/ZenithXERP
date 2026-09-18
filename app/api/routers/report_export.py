from typing import Annotated
from datetime import date
from fastapi import APIRouter, Depends, Query, Response
from fastapi.responses import StreamingResponse

from app.api.dependencies import get_company_context, get_container
from app.core.di_container import DIContainer
from app.database.session import DatabaseSession
from app.models.company import Company
from app.services.report_export_service import ReportExportService
from app.api.schemas.report_export import ReportExportResponse

router = APIRouter()

@router.get("/preview", response_model=ReportExportResponse)
def get_report_preview(
    report_type: str = Query(...),
    start_date: date = Query(...),
    end_date: date = Query(...),
    company_id: Annotated[str, Depends(get_company_context)] = None,
    container: Annotated[DIContainer, Depends(get_container)] = None
):
    """Get the preview data for a report (to display on screen)."""
    db = container.resolve(DatabaseSession)
    service = ReportExportService(db)
    return service.get_export_data(report_type, company_id, start_date, end_date)

@router.get("/export/excel")
def export_report_excel(
    report_type: str = Query(...),
    start_date: date = Query(...),
    end_date: date = Query(...),
    company_id: Annotated[str, Depends(get_company_context)] = None,
    container: Annotated[DIContainer, Depends(get_container)] = None
):
    """Download report as an Excel file."""
    db = container.resolve(DatabaseSession)
    service = ReportExportService(db)
    data = service.get_export_data(report_type, company_id, start_date, end_date)
    
    excel_stream = service.generate_excel(data)
    
    filename = f"{report_type}_{start_date}_{end_date}.xlsx".replace(" ", "_").lower()
    
    return StreamingResponse(
        iter([excel_stream.getvalue()]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@router.get("/export/csv")
def export_report_csv(
    report_type: str = Query(...),
    start_date: date = Query(...),
    end_date: date = Query(...),
    company_id: Annotated[str, Depends(get_company_context)] = None,
    container: Annotated[DIContainer, Depends(get_container)] = None
):
    """Download report as a CSV file."""
    db = container.resolve(DatabaseSession)
    service = ReportExportService(db)
    data = service.get_export_data(report_type, company_id, start_date, end_date)
    
    csv_stream = service.generate_csv(data)
    
    filename = f"{report_type}_{start_date}_{end_date}.csv".replace(" ", "_").lower()
    
    return Response(
        content=csv_stream.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
