"""
ZenithX ERP — Integrations API Router
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse

from app.api.dependencies import get_current_user, get_company_context, get_container
from app.api.schemas.integration import (
    IntegrationListResponse,
    IntegrationStatusResponse,
    ActionResponse,
    OAuthUrlResponse,
    SmtpConfigRequest,
    WhatsappConfigRequest,
)
from app.core.di_container import DIContainer
from app.models.api_user import ApiUser
from app.services.integration_service import IntegrationService

router = APIRouter(tags=["Integrations"])


def get_integration_service(
    container: DIContainer = Depends(get_container),
) -> IntegrationService:
    return container.resolve(IntegrationService)


@router.get("/", response_model=List[IntegrationListResponse])
def list_integrations(
    company_id: str = Depends(get_company_context),
    current_user: ApiUser = Depends(get_current_user),
    service: IntegrationService = Depends(get_integration_service),
):
    """List all available integrations and their current connection status."""
    return service.list_integrations(company_id)


@router.post("/connect/smtp", response_model=ActionResponse)
def connect_smtp(
    payload: SmtpConfigRequest,
    company_id: str = Depends(get_company_context),
    current_user: ApiUser = Depends(get_current_user),
    service: IntegrationService = Depends(get_integration_service),
):
    """Connect/Configure SMTP provider."""
    result = service.connect_provider(
        company_id=company_id,
        user_id=current_user.id,
        provider="smtp",
        config_data=payload.dict(),
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    
    # Test connection immediately
    test_result = service.test_connection(company_id, "smtp")
    if not test_result.get("success"):
        raise HTTPException(status_code=400, detail=test_result.get("error"))
        
    return ActionResponse(success=True, status="connected")


@router.post("/connect/whatsapp", response_model=ActionResponse)
def connect_whatsapp(
    payload: WhatsappConfigRequest,
    company_id: str = Depends(get_company_context),
    current_user: ApiUser = Depends(get_current_user),
    service: IntegrationService = Depends(get_integration_service),
):
    """Connect/Configure WhatsApp Cloud API provider."""
    result = service.connect_provider(
        company_id=company_id,
        user_id=current_user.id,
        provider="whatsapp",
        config_data=payload.dict(),
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    return ActionResponse(success=True, status="connected")


@router.post("/disconnect/{provider}", response_model=ActionResponse)
def disconnect_provider(
    provider: str,
    company_id: str = Depends(get_company_context),
    current_user: ApiUser = Depends(get_current_user),
    service: IntegrationService = Depends(get_integration_service),
):
    """Disconnect a provider and remove credentials."""
    result = service.disconnect_provider(company_id, provider)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    return ActionResponse(success=True, status="disconnected")


@router.post("/test/{provider}", response_model=ActionResponse)
def test_connection(
    provider: str,
    company_id: str = Depends(get_company_context),
    current_user: ApiUser = Depends(get_current_user),
    service: IntegrationService = Depends(get_integration_service),
):
    """Test the connection to a provider."""
    result = service.test_connection(company_id, provider)
    return ActionResponse(
        success=result.get("success", False),
        status=result.get("status"),
        error=result.get("error"),
    )


# ── OAuth Endpoints ───────────────────────────────────────────────────

@router.get("/oauth/{provider}/auth-url", response_model=OAuthUrlResponse)
def get_oauth_url(
    provider: str,
    redirect_uri: str = Query(...),
    company_id: str = Depends(get_company_context),
    current_user: ApiUser = Depends(get_current_user),
    service: IntegrationService = Depends(get_integration_service),
):
    """Get the authorization URL to initiate an OAuth flow."""
    if provider not in ["gmail", "outlook"]:
        raise HTTPException(status_code=400, detail="Provider does not support OAuth")
        
    url = service.get_oauth_auth_url(
        company_id=company_id,
        user_id=current_user.id,
        provider=provider,
        redirect_uri=redirect_uri,
    )
    if not url:
        raise HTTPException(status_code=400, detail="OAuth is not properly configured on the server")
    return OAuthUrlResponse(auth_url=url)


@router.post("/oauth/{provider}/callback", response_model=ActionResponse)
def oauth_callback(
    provider: str,
    code: str = Query(...),
    state: str = Query(...),
    redirect_uri: str = Query(...),
    company_id: str = Depends(get_company_context),
    current_user: ApiUser = Depends(get_current_user),
    service: IntegrationService = Depends(get_integration_service),
):
    """Handle the OAuth callback and exchange the code for tokens."""
    result = service.handle_oauth_callback(
        provider=provider,
        code=code,
        state=state,
        redirect_uri=redirect_uri,
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    return ActionResponse(success=True, status="connected")
