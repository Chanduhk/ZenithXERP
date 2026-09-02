from fastapi import APIRouter, Depends, Query, HTTPException, status
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from typing import Annotated, List, Optional
import os
import logging

from app.api.dependencies import get_company_context, get_container
from app.core.di_container import DIContainer
from app.api.schemas.returns import SalesReturnCreate, SalesReturnResponse
from app.services.return_service import SalesReturnService
from app.services.invoice_service import InvoiceService
from app.core.exceptions import EntityNotFoundError, ValidationError

router = APIRouter(tags=["Sales Returns"])
logger = logging.getLogger(__name__)

@router.get("", response_model=List[SalesReturnResponse])
def list_sales_returns(
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
    customer_id: Optional[str] = Query(None),
    invoice_id: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
):
    """List all sales returns for the company."""
    service = container.resolve(SalesReturnService)
    return service.list_returns(company_id, customer_id, invoice_id, search)

@router.get("/{return_id}", response_model=SalesReturnResponse)
def get_sales_return(
    return_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
):
    """Get a sales return by ID."""
    service = container.resolve(SalesReturnService)
    try:
        sr = service.get_return(return_id)
        if sr.company_id != company_id:
            raise HTTPException(status_code=403, detail="Not authorized to access this sales return")
        return sr
    except EntityNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/preview", response_model=SalesReturnResponse)
def preview_sales_return(
    data: SalesReturnCreate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
):
    """Preview a sales return calculation without saving it."""
    service = container.resolve(SalesReturnService)
    try:
        return service.build_preview(company_id, data.model_dump())
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))

@router.post("", response_model=SalesReturnResponse, status_code=status.HTTP_201_CREATED)
def create_sales_return(
    data: SalesReturnCreate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
):
    """Create a new sales return."""
    service = container.resolve(SalesReturnService)
    try:
        return service.create_return(company_id, data.model_dump())
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except EntityNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/{return_id}/cancel", response_model=SalesReturnResponse)
def cancel_sales_return(
    return_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
):
    """Cancel a sales return."""
    service = container.resolve(SalesReturnService)
    try:
        return service.cancel_return(return_id, company_id)
    except EntityNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))

@router.get("/{return_id}/pdf", response_class=FileResponse)
def get_sales_return_pdf(
    return_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
):
    """Generate and download the sales return PDF."""
    return_service = container.resolve(SalesReturnService)
    from app.services.pdf_service import PDFService
    pdf_service = container.resolve(PDFService)
    
    try:
        sr = return_service.get_return(return_id)
        if sr.company_id != company_id:
            raise HTTPException(status_code=403, detail="Not authorized to access this return")
            
        from app.repositories.company_repository import CompanyRepository
        company_repo = container.resolve(CompanyRepository)
        company = company_repo.get_by_id(company_id)
            
        pdf_path = pdf_service.generate_sales_return_pdf(sr, company)
        
        return FileResponse(
            path=pdf_path,
            media_type="application/pdf",
            filename=f"Return_{sr.return_number.replace('/', '_')}.pdf",
            background=BackgroundTask(os.remove, pdf_path)
        )
    except EntityNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
