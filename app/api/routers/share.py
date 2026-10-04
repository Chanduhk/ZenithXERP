"""
ZenithX ERP — Public Share Router

Serves shared document PDFs without requiring user authentication.
Authorization is handled via a secure, time-limited share token.
"""

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import Response, JSONResponse
from typing import Annotated

from app.api.dependencies import get_container
from app.core.di_container import DIContainer
from app.services.pdf_render_service import PDFRenderService
from app.config.app_config import AppConfig

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Share"])


@router.get("/{token}")
async def get_shared_document(
    token: str,
    container: Annotated[DIContainer, Depends(get_container)],
):
    """
    Public endpoint — no user JWT required.

    Validates the share token, then generates and streams the PDF
    using the existing canonical Playwright render pipeline.
    """
    pdf_render_service = container.resolve(PDFRenderService)
    settings = AppConfig.get_instance().settings

    # 1. Validate share token
    try:
        payload = pdf_render_service.validate_share_token(token)
    except ValueError as e:
        error_msg = str(e)
        if "expired" in error_msg.lower():
            return JSONResponse(
                status_code=410,
                content={"detail": "This share link has expired."},
            )
        return JSONResponse(
            status_code=401,
            content={"detail": "This share link is invalid."},
        )

    doc_type = payload.get("doc_type")
    doc_id = payload.get("doc_id")
    company_id = payload.get("company_id")

    if not all([doc_type, doc_id, company_id]):
        return JSONResponse(
            status_code=401,
            content={"detail": "This share link is invalid."},
        )

    if doc_type not in ("invoice", "quotation"):
        return JSONResponse(
            status_code=401,
            content={"detail": "This share link is invalid."},
        )

    # 2. Verify document and company still exist
    from sqlalchemy.orm import Session
    from app.repositories.company_repository import CompanyRepository

    db = container.resolve(Session)
    company_repo = CompanyRepository(db)
    company = company_repo.get_by_id(company_id)
    if not company:
        return JSONResponse(
            status_code=404,
            content={"detail": "This document is no longer available."},
        )

    if doc_type == "invoice":
        from app.repositories.invoice_repository import InvoiceRepository
        invoice_repo = InvoiceRepository(db)
        document = invoice_repo.get_for_print(doc_id)
        if not document or document.company_id != company_id:
            return JSONResponse(
                status_code=404,
                content={"detail": "This document is no longer available."},
            )
        doc_number = getattr(document, "invoice_number", doc_id)
    else:
        from app.repositories.quotation_repository import QuotationRepository
        quotation_repo = QuotationRepository(db)
        document = quotation_repo.get_quotation_with_details(doc_id)
        if not document or document.company_id != company_id:
            return JSONResponse(
                status_code=404,
                content={"detail": "This document is no longer available."},
            )
        doc_number = getattr(document, "document_number", doc_id)

    # 3. Generate PDF using PDFRenderService
    try:
        # Create one-time render token
        render_token = pdf_render_service.create_render_token(doc_type, doc_id, company_id)
        
        # Build frontend URL for print layout
        base_url = str(settings.FRONTEND_BASE_URL).rstrip("/")
        frontend_url = f"{base_url}/print/{doc_type}/{doc_id}?render_token={render_token}"
        
        # Generate PDF via headless chromium
        pdf_bytes = await pdf_render_service.generate_pdf(frontend_url)
    except Exception as e:
        logger.error(f"Share PDF generation failed for {doc_type}/{doc_id}: {e}")
        return JSONResponse(
            status_code=500,
            content={"detail": "Failed to generate the document. Please try again later."},
        )

    # 4. Return PDF inline for browser viewing
    safe_number = str(doc_number).replace("/", "_")
    filename = f"{doc_type.title()}_{safe_number}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{filename}"'
        }
    )
