"""
ZenithX ERP — Communications API Router
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import get_current_user, get_company_context, get_container
from app.api.schemas.integration import ActionResponse
from app.api.schemas.communication import SendDocumentRequest, ShareDocumentRequest, CommunicationLogResponse
from app.core.di_container import DIContainer
from app.models.api_user import ApiUser
from app.services.communication_service import CommunicationService

router = APIRouter(tags=["Communications"])


def get_communication_service(
    container: DIContainer = Depends(get_container),
) -> CommunicationService:
    return container.resolve(CommunicationService)


@router.post("/send", response_model=ActionResponse)
def send_document(
    payload: SendDocumentRequest,
    company_id: str = Depends(get_company_context),
    current_user: ApiUser = Depends(get_current_user),
    service: CommunicationService = Depends(get_communication_service),
):
    """Generate PDF and send document via provider."""
    result = service.send_document(
        company_id=company_id,
        user_id=current_user.id,
        provider_key=payload.provider,
        document_type=payload.document_type,
        document_id=payload.document_id,
        recipient=payload.recipient,
        subject=payload.subject,
        message=payload.message,
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    return ActionResponse(
        success=True,
        status=result.get("status"),
    )


@router.post("/share")
def share_document(
    payload: ShareDocumentRequest,
    company_id: str = Depends(get_company_context),
    current_user: ApiUser = Depends(get_current_user),
    service: CommunicationService = Depends(get_communication_service),
):
    """Frontend-compatible share route for invoices and quotations."""
    # Determine provider key based on channel
    channel = payload.channel.lower()
    provider_key = "whatsapp" if channel == "whatsapp" else "smtp"

    # Check if there is an active provider config for email (could be gmail, outlook, smtp)
    if channel != "whatsapp":
        for cand in ["smtp", "gmail", "outlook"]:
            cfg = service._integration_service.get_decrypted_config(company_id, cand)
            if cfg:
                provider_key = cand
                break

    result = service.send_document(
        company_id=company_id,
        user_id=current_user.id,
        provider_key=provider_key,
        document_type=payload.entity_type,
        document_id=payload.entity_id,
        recipient=payload.recipient,
        subject=payload.subject or f"{payload.entity_type.title()} from ZenithX",
        message=payload.body,
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    return {
        "success": True,
        "status": result.get("status"),
        "log_id": result.get("log_id", "")
    }



@router.get("/history/{document_type}/{document_id}", response_model=List[CommunicationLogResponse])
def get_communication_history(
    document_type: str,
    document_id: str,
    company_id: str = Depends(get_company_context),
    current_user: ApiUser = Depends(get_current_user),
    service: CommunicationService = Depends(get_communication_service),
):
    """Get the communication history for a specific document."""
    # Note: Security relies on the fact that CommunicationLog is bound to company_id,
    # but strictly we should check if the doc belongs to company_id as well.
    # The repository could filter by company_id if needed, but get_history returns 
    # all logs for doc_id. Let's add company_id filter in a robust way, or rely on 
    # doc ownership which was verified at send time.
    
    logs = service.get_history(document_type, document_id)
    # Ensure logs belong to current company
    return [log for log in logs if log.company_id == company_id]
