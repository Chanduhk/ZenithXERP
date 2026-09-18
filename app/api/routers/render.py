from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Annotated

from app.api.dependencies import get_container
from app.core.di_container import DIContainer
from sqlalchemy.orm import Session

from app.services.pdf_render_service import PDFRenderService
from app.repositories.invoice_repository import InvoiceRepository
from app.repositories.quotation_repository import QuotationRepository
from app.repositories.company_repository import CompanyRepository
from app.repositories.customer_repository import CustomerRepository

router = APIRouter(tags=["Render"])

@router.get("/data")
def get_render_data(
    container: Annotated[DIContainer, Depends(get_container)],
    render_token: str = Query(..., description="Short-lived render token"),
):
    """
    Returns the pre-loaded Document, Company, and Customer data directly
    so the frontend doesn't need to authenticate via normal API routes.
    The render_token serves as one-time authorization.
    """
    pdf_render_service = container.resolve(PDFRenderService)
    db = container.resolve(Session)

    try:
        # Validate and consume token
        payload = pdf_render_service.validate_render_token(render_token)
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))

    doc_type = payload.get("doc_type")
    doc_id = payload.get("doc_id")
    company_id = payload.get("company_id")

    company_repo = CompanyRepository(db)
    customer_repo = CustomerRepository(db)

    company = company_repo.get_by_id(company_id)
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    document = None
    customer = None

    if doc_type == "invoice":
        invoice_repo = InvoiceRepository(db)
        document = invoice_repo.get_for_print(doc_id)
        if not document or document.company_id != company_id:
            raise HTTPException(status_code=404, detail="Invoice not found")
        if document.customer_id:
            customer = customer_repo.get_by_id(document.customer_id)
            if customer and customer.company_id != company_id:
                customer = None

    elif doc_type == "quotation":
        from app.services.quotation_service import QuotationService
        from app.api.schemas.quotation import QuotationDetailResponse
        quotation_service = container.resolve(QuotationService)
        document_model = quotation_service.get_quotation_details(doc_id)
        if not document_model or document_model.company_id != company_id:
            raise HTTPException(status_code=404, detail="Quotation not found")
        if document_model.customer_id:
            customer = customer_repo.get_by_id(document_model.customer_id)
            if customer and customer.company_id != company_id:
                customer = None
        document = QuotationDetailResponse.model_validate(document_model).model_dump()
    else:
        raise HTTPException(status_code=400, detail="Invalid document type")

    company_dict = {c.name: getattr(company, c.name) for c in company.__table__.columns}
    if company.logo_path:
        company_dict["logo_url"] = f"/api/v1/render/logo/{company.id}?render_token={render_token}"

    return {
        "type": doc_type,
        "company": company_dict,
        "customer": customer,
        "document": document
    }

from fastapi.responses import FileResponse
from app.config.app_config import AppConfig

@router.get("/logo/{company_id}")
def get_render_logo(
    company_id: str,
    render_token: str,
    container: Annotated[DIContainer, Depends(get_container)]
):
    """
    Securely serve the company logo to the headless Playwright browser 
    using the render_token instead of requiring a normal user session.
    """
    pdf_render_service = container.resolve(PDFRenderService)
    try:
        payload = pdf_render_service.validate_render_token(render_token)
        if payload.get("company_id") != company_id:
            raise ValueError("Token does not match company")
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))
        
    db = container.resolve(Session)
    company_repo = CompanyRepository(db)
    company = company_repo.get_by_id(company_id)
    if not company or not company.logo_path:
        raise HTTPException(status_code=404, detail="Logo not found")
        
    import os
    import mimetypes

    logo_path = company.logo_path
    if not logo_path or not os.path.exists(logo_path):
        raise HTTPException(status_code=404, detail="Logo file not found on disk")
        
    mime_type, _ = mimetypes.guess_type(logo_path)
    return FileResponse(path=logo_path, media_type=mime_type or "image/png")

