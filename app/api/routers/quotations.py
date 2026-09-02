from fastapi import APIRouter, Depends, Query, HTTPException, status
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from typing import Annotated, Optional, List
import os

from app.api.dependencies import get_company_context, get_container
from app.core.di_container import DIContainer
from app.services.quotation_service import QuotationService
from app.api.schemas.quotation import (
    QuotationListResponse, QuotationDetailResponse,
    QuotationCreate, QuotationUpdate
)
from app.api.schemas.invoice import InvoiceDetailResponse
from app.core.exceptions import EntityNotFoundError, ValidationError, IntegrityError
from app.api.schemas.pagination import PaginatedResponse

router = APIRouter(tags=["Quotations"])

@router.get("", response_model=PaginatedResponse[QuotationListResponse])
def list_quotations(
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
    search: Optional[str] = None
):
    """
    Retrieve a list of quotations for the authorized company.
    """
    quotation_service = container.resolve(QuotationService)
    
    paginated_result = quotation_service.get_quotations(
        company_id=company_id,
        search_term=search or ""
    )
    
    return {
        "items": paginated_result["items"],
        "total": paginated_result["total"],
        "page": paginated_result["page"],
        "per_page": paginated_result["per_page"]
    }

@router.get("/{quotation_id}", response_model=QuotationDetailResponse)
def get_quotation(
    quotation_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """
    Retrieve full details of a quotation, including line items.
    """
    quotation_service = container.resolve(QuotationService)
    
    try:
        quotation = quotation_service.get_quotation_details(quotation_id)
    except EntityNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Quotation not found: {quotation_id}"
        )
        
    if quotation.company_id != company_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Quotation not found: {quotation_id}"
        )
        
    return quotation

@router.post("", response_model=QuotationDetailResponse, status_code=status.HTTP_201_CREATED)
def create_quotation(
    data: QuotationCreate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """
    Create a new quotation/estimate.
    """
    quotation_service = container.resolve(QuotationService)
    try:
        q = quotation_service.create_quotation(company_id, data.model_dump(exclude_unset=True))
        return quotation_service.get_quotation_details(q.id)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except IntegrityError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except EntityNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/preview", response_model=QuotationDetailResponse)
def preview_quotation(
    data: QuotationCreate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """Calculate and return the quotation preview without saving it to the database."""
    service = container.resolve(QuotationService)
    try:
        return service.build_preview_quotation(company_id, data.model_dump(exclude_unset=True))
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except EntityNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/preview-pdf", response_class=FileResponse)
def preview_quotation_pdf(
    data: QuotationCreate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """Generate and return a temporary PDF preview without saving it to the database."""
    service = container.resolve(QuotationService)
    try:
        quotation = service.build_preview_quotation(company_id, data.model_dump(exclude_unset=True))
        
        # We need to temporarily save a PDF and return it.
        # Let's use service._render_simple_pdf to create a temporary PDF.
        from app.config.app_config import AppConfig
        import os
        from starlette.background import BackgroundTask
        
        path = AppConfig.get_instance().paths.documents_dir / "quotations" / f"Quotation_Preview.pdf"
        path.parent.mkdir(parents=True, exist_ok=True)
        service._render_simple_pdf(quotation, path)
        
        return FileResponse(
            path=path,
            media_type="application/pdf",
            filename=f"quotation_preview.pdf",
            background=BackgroundTask(os.remove, path)
        )
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except EntityNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.put("/{quotation_id}", response_model=QuotationDetailResponse)
def update_quotation(
    quotation_id: str,
    data: QuotationUpdate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """
    Update an existing quotation.
    """
    quotation_service = container.resolve(QuotationService)
    
    try:
        existing = quotation_service.get_quotation_details(quotation_id)
        if existing.company_id != company_id:
            raise EntityNotFoundError("Quotation", quotation_id)
    except EntityNotFoundError:
        raise HTTPException(status_code=404, detail="Quotation not found")
        
    try:
        q = quotation_service.update_quotation(quotation_id, data.model_dump(exclude_unset=True))
        return quotation_service.get_quotation_details(q.id)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except EntityNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.delete("/{quotation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_quotation(
    quotation_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """
    Soft-delete a quotation.
    """
    quotation_service = container.resolve(QuotationService)
    
    try:
        existing = quotation_service.get_quotation_details(quotation_id)
        if existing.company_id != company_id:
            raise EntityNotFoundError("Quotation", quotation_id)
    except EntityNotFoundError:
        raise HTTPException(status_code=404, detail="Quotation not found")
        
    try:
        quotation_service.delete_quotation(quotation_id)
    except EntityNotFoundError:
        raise HTTPException(status_code=404, detail="Quotation not found")

@router.post("/{quotation_id}/duplicate", response_model=QuotationDetailResponse, status_code=status.HTTP_201_CREATED)
def duplicate_quotation(
    quotation_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """
    Duplicate a quotation.
    """
    quotation_service = container.resolve(QuotationService)
    
    try:
        existing = quotation_service.get_quotation_details(quotation_id)
        if existing.company_id != company_id:
            raise EntityNotFoundError("Quotation", quotation_id)
    except EntityNotFoundError:
        raise HTTPException(status_code=404, detail="Quotation not found")
        
    try:
        q = quotation_service.duplicate_quotation(quotation_id)
        return quotation_service.get_quotation_details(q.id)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except IntegrityError as e:
        raise HTTPException(status_code=409, detail=str(e))

@router.get("/{quotation_id}/pdf", response_class=FileResponse)
def get_quotation_pdf(
    quotation_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """
    Generate and download the quotation PDF.
    """
    quotation_service = container.resolve(QuotationService)
    
    try:
        quotation = quotation_service.get_quotation_details(quotation_id)
    except EntityNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Quotation not found: {quotation_id}"
        )
        
    if quotation.company_id != company_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have access to this quotation."
        )

    pdf_path = quotation_service.export_pdf(quotation_id)
    
    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=f"quotation_{quotation.document_number.replace('/', '_')}.pdf",
        background=BackgroundTask(os.remove, pdf_path)
    )

@router.post("/{quotation_id}/convert-to-invoice", response_model=InvoiceDetailResponse, status_code=status.HTTP_201_CREATED)
def convert_to_invoice(
    quotation_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """
    Convert a quotation into an invoice.
    """
    from app.services.invoice_service import InvoiceService
    
    invoice_service = container.resolve(InvoiceService)
    quotation_service = container.resolve(QuotationService)
    
    # Pre-check quotation exists and belongs to company
    try:
        quotation = quotation_service.get_quotation_details(quotation_id)
        if quotation.company_id != company_id:
            raise EntityNotFoundError("Quotation", quotation_id)
    except EntityNotFoundError:
        raise HTTPException(status_code=404, detail="Quotation not found")
        
    try:
        # Pass empty dict for data since frontend conversion just relies on existing quotation data
        invoice = invoice_service.create_from_quotation(company_id, quotation_id, {})
        quotation_service.mark_converted(quotation_id)
        
        # Reload the invoice details to get related objects like customer
        return invoice_service.get_invoice(invoice.id)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except EntityNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
