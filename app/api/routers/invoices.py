from fastapi import APIRouter, Depends, Query, HTTPException, status
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask
from typing import Annotated, Optional, List
import os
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

@router.post("/preview-pdf", response_class=FileResponse)
def preview_invoice_pdf(
    data: InvoiceCreate,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """
    Generate and return a temporary PDF preview without saving it to the database.
    """
    invoice_service = container.resolve(InvoiceService)
    try:
        invoice = invoice_service.build_preview_invoice(company_id, data.model_dump(exclude_unset=True))
        company = invoice_service._company_repo.get_by_id(company_id)
        if not company:
            raise EntityNotFoundError("Company", company_id)
            
        pdf_path = invoice_service._pdf_service.generate_invoice_pdf(invoice, company, invoice.customer)
        
        return FileResponse(
            path=pdf_path,
            media_type="application/pdf",
            filename=f"invoice_preview.pdf",
            background=BackgroundTask(os.remove, pdf_path)
        )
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

@router.get("/{invoice_id}/pdf", response_class=FileResponse)
def get_invoice_pdf(
    invoice_id: str,
    company_id: Annotated[str, Depends(get_company_context)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """
    Generate and download the invoice PDF.
    """
    invoice_service = container.resolve(InvoiceService)
    
    try:
        invoice = invoice_service.get_invoice(invoice_id)
    except EntityNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice not found: {invoice_id}"
        )
        
    # Enforce strict multi-tenant isolation
    if invoice.company_id != company_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have access to this invoice."
        )

    pdf_path = invoice_service.generate_invoice_pdf(invoice_id)
    
    # Clean up the file after returning it to avoid disk accumulation
    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=f"invoice_{invoice.invoice_number.replace('/', '_')}.pdf",
        background=BackgroundTask(os.remove, pdf_path)
    )
