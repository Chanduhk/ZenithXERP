from fastapi import APIRouter, Depends, Query, HTTPException, status
from typing import Annotated, Optional, List
from datetime import date

from app.api.dependencies import get_current_api_user, get_company_context, get_container
from app.core.di_container import DIContainer
from app.services.invoice_service import InvoiceService
from app.services.payment_service import PaymentService
from app.api.schemas.invoice import (
    InvoiceListResponse, InvoiceDetailResponse,
    InvoiceCreate, InvoiceUpdate, PaymentCreate, PaymentResponse
)
from app.models.invoice import InvoiceType, InvoiceStatus
from app.core.exceptions import EntityNotFoundError, ValidationError
from app.api.schemas.pagination import PaginatedResponse

router = APIRouter(tags=["Invoices"])

@router.get("", response_model=PaginatedResponse[InvoiceListResponse])
def list_invoices(
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=100),
    search: Optional[str] = None,
    status_filter: Optional[InvoiceStatus] = Query(None, alias="status"),
    invoice_type: Optional[InvoiceType] = None,
    customer_id: Optional[str] = None,
    project_id: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
):
    """
    Retrieve a paginated list of invoices for the authorized company.
    Supports filtering by status, type, customer, project, date range, and searching by invoice number or customer name.
    """
    invoice_service = container.resolve(InvoiceService)
    
    # Delegate to domain business logic
    paginated_result = invoice_service.get_invoices(
        company_id=company_id,
        invoice_type=invoice_type,
        status=status_filter,
        customer_id=customer_id,
        project_id=project_id,
        date_from=date_from,
        date_to=date_to,
        search_term=search,
        page=page,
        per_page=per_page
    )
    
    return {
        "items": paginated_result["items"],
        "total": paginated_result["total"],
        "page": paginated_result["page"],
        "per_page": paginated_result["per_page"]
    }

@router.get("/{invoice_id}", response_model=InvoiceDetailResponse)
def get_invoice(
    invoice_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """
    Retrieve full details of an invoice, including line items and payments.
    """
    invoice_service = container.resolve(InvoiceService)
    
    try:
        invoice = invoice_service.get_invoice(invoice_id)
    except EntityNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice not found: {invoice_id}"
        )
        
    # Enforce strict multi-tenant isolation at the detail level
    if invoice.company_id != company_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice not found: {invoice_id}"
        )
        
    return invoice

@router.post("", response_model=InvoiceDetailResponse, status_code=status.HTTP_201_CREATED)
def create_invoice(
    data: InvoiceCreate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """
    Create a new invoice and calculate all totals/taxes.
    """
    invoice_service = container.resolve(InvoiceService)
    try:
        return invoice_service.create_invoice(company_id, data.model_dump(exclude_unset=True))
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except EntityNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        import traceback
        import sys
        print("======== FORENSIC INVOICE CREATION FAILURE ========", file=sys.stderr)
        print("EXCEPTION TYPE:", type(e), file=sys.stderr)
        print("MESSAGE:", str(e), file=sys.stderr)
        if hasattr(e, 'orig'):
            print("DBAPI ERROR:", e.orig, file=sys.stderr)
            if hasattr(e.orig, 'sqlite_errorcode'):
                print("SQLITE CODE:", e.orig.sqlite_errorcode, file=sys.stderr)
        if hasattr(e, 'statement'):
            print("STATEMENT:", getattr(e, 'statement', 'N/A'), file=sys.stderr)
        if hasattr(e, 'params'):
            print("PARAMS:", getattr(e, 'params', 'N/A'), file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        print("===================================================", file=sys.stderr)
        raise

@router.post("/preview", response_model=InvoiceDetailResponse)
def preview_invoice(
    data: InvoiceCreate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """
    Calculate and return the invoice preview without saving it to the database.
    """
    invoice_service = container.resolve(InvoiceService)
    try:
        return invoice_service.build_preview_invoice(company_id, data.model_dump(exclude_unset=True))
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except EntityNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.put("/{invoice_id}", response_model=InvoiceDetailResponse)
def update_invoice(
    invoice_id: str,
    data: InvoiceUpdate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """
    Update an existing invoice and recalculate totals/taxes.
    """
    invoice_service = container.resolve(InvoiceService)
    
    # Pre-check isolation
    try:
        existing = invoice_service.get_invoice(invoice_id)
        if existing.company_id != company_id:
            raise EntityNotFoundError("Invoice", invoice_id)
    except EntityNotFoundError:
        raise HTTPException(status_code=404, detail="Invoice not found")
        
    try:
        return invoice_service.update_invoice(invoice_id, data.model_dump(exclude_unset=True))
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except EntityNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.delete("/{invoice_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_invoice(
    invoice_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """
    Soft-delete an invoice and restore any deducted inventory stock.
    """
    invoice_service = container.resolve(InvoiceService)
    
    # Pre-check isolation
    try:
        existing = invoice_service.get_invoice(invoice_id)
        if existing.company_id != company_id:
            raise EntityNotFoundError("Invoice", invoice_id)
    except EntityNotFoundError:
        raise HTTPException(status_code=404, detail="Invoice not found")
        
    try:
        invoice_service.delete_invoice(invoice_id)
    except EntityNotFoundError:
        raise HTTPException(status_code=404, detail="Invoice not found")
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))

@router.post("/from-quotation/{quotation_id}", response_model=InvoiceDetailResponse, status_code=status.HTTP_201_CREATED)
def create_invoice_from_quotation(
    quotation_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
    data: Optional[dict] = None
):
    """
    Convert a quotation/estimate into an invoice.
    """
    invoice_service = container.resolve(InvoiceService)
    try:
        return invoice_service.create_from_quotation(company_id, quotation_id, data or {})
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except EntityNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/{invoice_id}/payments", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
def record_payment(
    invoice_id: str,
    data: PaymentCreate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """
    Record a payment against an invoice and update its balance.
    """
    payment_service = container.resolve(PaymentService)
    try:
        data_dict = data.model_dump(exclude_unset=True)
        if "payment_method" in data_dict and data_dict["payment_method"]:
            data_dict["payment_method"] = data_dict["payment_method"].value
        return payment_service.record_payment(company_id, invoice_id, data_dict)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except EntityNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/{invoice_id}/payments", response_model=List[PaymentResponse])
def get_payment_history(
    invoice_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """
    Return the persisted payment history for an invoice.
    """
    invoice_service = container.resolve(InvoiceService)
    
    # Pre-check isolation
    try:
        existing = invoice_service.get_invoice(invoice_id)
        if existing.company_id != company_id:
            raise EntityNotFoundError("Invoice", invoice_id)
    except EntityNotFoundError:
        raise HTTPException(status_code=404, detail="Invoice not found")
        
    payment_service = container.resolve(PaymentService)
    return payment_service.get_payment_history(invoice_id)

@router.get("/{invoice_id}/pdf")
async def generate_invoice_pdf(
    invoice_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """
    Generate an A4 PDF for an invoice using the canonical React template via Playwright.
    """
    from fastapi.responses import Response
    from app.services.pdf_render_service import PDFRenderService
    from app.config.app_config import AppConfig
    
    invoice_service = container.resolve(InvoiceService)
    pdf_render_service = container.resolve(PDFRenderService)
    settings = AppConfig.get_instance().settings
    
    try:
        invoice = invoice_service.get_invoice(invoice_id)
        if invoice.company_id != company_id:
            raise EntityNotFoundError("Invoice", invoice_id)
    except EntityNotFoundError:
        raise HTTPException(status_code=404, detail="Invoice not found")
        
    try:
        # 1. Create one-time render token
        token = pdf_render_service.create_render_token("invoice", invoice_id, company_id)
        
        # 2. Build frontend URL for print layout
        import sys, os
        if getattr(sys, 'frozen', False):
            backend_port = os.getenv("ZENITHX_BACKEND_PORT", "8000")
            base_url = f"http://localhost:{backend_port}"
        else:
            base_url = str(settings.FRONTEND_BASE_URL).rstrip("/")
        
        frontend_url = f"{base_url}/print/invoice/{invoice_id}?render_token={token}"
        
        # 3. Generate PDF via headless chromium
        pdf_bytes = await pdf_render_service.generate_pdf(frontend_url)
        
        # 4. Return as downloadable file
        safe_number = invoice.invoice_number.replace("/", "_") if invoice.invoice_number else invoice_id
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="Invoice_{safe_number}.pdf"'
            }
        )
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"PDF Generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"PDF Generation failed: {e}")


@router.post("/{invoice_id}/share-link")
def create_invoice_share_link(
    invoice_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)],
):
    """
    Generate a secure, time-limited share link for an invoice.
    The link allows public access to the invoice PDF without authentication.
    """
    from app.services.pdf_render_service import PDFRenderService
    from app.config.app_config import AppConfig
    from datetime import datetime, timezone, timedelta

    invoice_service = container.resolve(InvoiceService)
    pdf_render_service = container.resolve(PDFRenderService)
    settings = AppConfig.get_instance().settings

    try:
        invoice = invoice_service.get_invoice(invoice_id)
        if invoice.company_id != company_id:
            raise EntityNotFoundError("Invoice", invoice_id)
    except EntityNotFoundError:
        raise HTTPException(status_code=404, detail="Invoice not found")

    share_token = pdf_render_service.create_share_token("invoice", invoice_id, company_id)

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
