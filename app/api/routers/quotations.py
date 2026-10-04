from fastapi import APIRouter, Depends, Query, HTTPException, status
from typing import Annotated, Optional, List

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

@router.get("/{quotation_id}/pdf")
async def generate_quotation_pdf(
    quotation_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """
    Generate an A4 PDF for a quotation using the canonical React template via Playwright.
    """
    from fastapi.responses import Response
    from app.services.pdf_render_service import PDFRenderService
    from app.config.app_config import AppConfig
    
    quotation_service = container.resolve(QuotationService)
    pdf_render_service = container.resolve(PDFRenderService)
    settings = AppConfig.get_instance().settings
    
    try:
        quotation = quotation_service.get_quotation_details(quotation_id)
        if quotation.company_id != company_id:
            raise EntityNotFoundError("Quotation", quotation_id)
    except EntityNotFoundError:
        raise HTTPException(status_code=404, detail="Quotation not found")
        
    try:
        # 1. Create one-time render token
        token = pdf_render_service.create_render_token("quotation", quotation_id, company_id)
        
        # 2. Build frontend URL for print layout
        import sys, os
        if getattr(sys, 'frozen', False):
            backend_port = os.getenv("ZENITHX_BACKEND_PORT", "8000")
            base_url = f"http://localhost:{backend_port}"
        else:
            base_url = str(settings.FRONTEND_BASE_URL).rstrip("/")
            
        frontend_url = f"{base_url}/print/quotation/{quotation_id}?render_token={token}"
        
        # 3. Generate PDF via headless chromium
        pdf_bytes = await pdf_render_service.generate_pdf(frontend_url)
        
        # 4. Return as downloadable file
        safe_number = quotation.document_number.replace("/", "_") if quotation.document_number else quotation_id
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="Quotation_{safe_number}.pdf"'
            }
        )
    except Exception as e:
        import traceback
        import logging
        traceback.print_exc()
        logging.getLogger(__name__).error(f"PDF Generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"PDF Generation failed: {e}")


@router.post("/{quotation_id}/share-link")
def create_quotation_share_link(
    quotation_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
):
    """
    Generate a secure, time-limited share link for a quotation.
    The link allows public access to the quotation PDF without authentication.
    """
    from app.services.pdf_render_service import PDFRenderService
    from app.config.app_config import AppConfig
    from datetime import datetime, timezone, timedelta

    quotation_service = container.resolve(QuotationService)
    pdf_render_service = container.resolve(PDFRenderService)
    settings = AppConfig.get_instance().settings

    try:
        quotation = quotation_service.get_quotation_details(quotation_id)
        if quotation.company_id != company_id:
            raise EntityNotFoundError("Quotation", quotation_id)
    except EntityNotFoundError:
        raise HTTPException(status_code=404, detail="Quotation not found")

    share_token = pdf_render_service.create_share_token("quotation", quotation_id, company_id)

    # Use the backend URL for the share link (API serves the PDF)
    base_url = str(settings.FRONTEND_BASE_URL).rstrip("/")
    # Derive API base from the backend (port configurable, 8000 by default)
    import os
    backend_port = os.getenv("ZENITHX_BACKEND_PORT", "8000")
    api_base = base_url.replace(":5173", f":{backend_port}").replace(":5174", f":{backend_port}").replace(":5175", f":{backend_port}")
    share_url = f"{api_base}/api/v1/share/{share_token}"

    expires_at = datetime.now(timezone.utc) + timedelta(days=pdf_render_service.SHARE_TOKEN_EXPIRY_DAYS)

    return {
        "share_url": share_url,
        "expires_at": expires_at.isoformat(),
    }
