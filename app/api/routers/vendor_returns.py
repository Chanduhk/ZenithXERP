from fastapi import APIRouter, Depends, Query, HTTPException, status
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from typing import Annotated, List, Optional
import os
import logging

from app.api.dependencies import get_company_context, get_container
from app.core.di_container import DIContainer
from app.api.schemas.returns import VendorReturnCreate, VendorReturnResponse
from app.services.return_service import VendorReturnService
from app.services.pdf_service import PDFService
from app.core.exceptions import EntityNotFoundError, ValidationError

router = APIRouter(tags=["Vendor Returns"])
logger = logging.getLogger(__name__)

@router.get("", response_model=List[VendorReturnResponse])
def list_vendor_returns(
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
    vendor_id: Optional[str] = Query(None, description="Filter by vendor"),
    vendor_bill_id: Optional[str] = Query(None, description="Filter by vendor bill"),
    search: Optional[str] = Query(None, description="Search term"),
):
    """List all vendor returns for the company."""
    service = container.resolve(VendorReturnService)
    return service.list_returns(company_id, vendor_id, vendor_bill_id, search)

@router.get("/{return_id}", response_model=VendorReturnResponse)
def get_vendor_return(
    return_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
):
    """Get a vendor return by ID."""
    service = container.resolve(VendorReturnService)
    try:
        vr = service.get_return(return_id)
        if vr.company_id != company_id:
            raise HTTPException(status_code=403, detail="Not authorized to access this vendor return")
        return vr
    except EntityNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/preview", response_model=VendorReturnResponse)
def preview_vendor_return(
    data: VendorReturnCreate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
):
    """Preview a vendor return calculation without saving it."""
    service = container.resolve(VendorReturnService)
    try:
        return service.build_preview(company_id, data.model_dump())
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))

@router.post("", response_model=VendorReturnResponse, status_code=status.HTTP_201_CREATED)
def create_vendor_return(
    data: VendorReturnCreate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
):
    """Create a new vendor return."""
    service = container.resolve(VendorReturnService)
    try:
        return service.create_return(company_id, data.model_dump())
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except EntityNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/{return_id}/cancel", response_model=VendorReturnResponse)
def cancel_vendor_return(
    return_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
):
    """Cancel a vendor return."""
    service = container.resolve(VendorReturnService)
    try:
        return service.cancel_return(return_id, company_id)
    except EntityNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))

@router.get("/{return_id}/pdf", response_class=FileResponse)
def get_vendor_return_pdf(
    return_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
):
    """Generate and download the vendor return PDF."""
    return_service = container.resolve(VendorReturnService)
    pdf_service = container.resolve(PDFService)
    
    try:
        vr = return_service.get_return(return_id)
        if vr.company_id != company_id:
            raise HTTPException(status_code=403, detail="Not authorized to access this vendor return")
            
        from app.repositories.company_repository import CompanyRepository
        company_repo = container.resolve(CompanyRepository)
        company = company_repo.get_by_id(company_id)
            
        pdf_path = pdf_service.generate_vendor_return_pdf(vr, company)
        
        return FileResponse(
            path=pdf_path,
            media_type="application/pdf",
            filename=f"VendorReturn_{vr.return_number.replace('/', '_')}.pdf",
            background=BackgroundTask(os.remove, pdf_path)
        )
    except EntityNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
