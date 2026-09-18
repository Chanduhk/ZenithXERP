"""
ZenithX ERP — Integration API Schemas
"""

from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field


class IntegrationStatusResponse(BaseModel):
    """Response representing the connection status of a single provider."""

    provider: str
    name: str
    status: str
    account_identifier: Optional[str] = None


class IntegrationListResponse(BaseModel):
    """Response for listing all integrations."""

    provider: str
    name: str
    description: str
    auth_type: str
    icon: str
    status: str
    account_identifier: Optional[str] = None
    last_verified_at: Optional[str] = None


class SmtpConfigRequest(BaseModel):
    """Request for configuring SMTP provider."""

    smtp_host: str = Field(..., min_length=1)
    smtp_port: int = Field(..., gt=0)
    smtp_username: str = Field(..., min_length=1)
    smtp_password: str = Field(..., min_length=1)
    from_email: str = Field(..., min_length=1)
    from_name: Optional[str] = None
    use_tls: bool = True


class WhatsappConfigRequest(BaseModel):
    """Request for configuring WhatsApp Cloud API provider."""

    phone_number_id: str = Field(..., min_length=1)
    access_token: str = Field(..., min_length=1)


class ActionResponse(BaseModel):
    """Generic action response."""

    success: bool
    status: Optional[str] = None
    error: Optional[str] = None


class OAuthUrlResponse(BaseModel):
    """Response for OAuth URL generation."""

    auth_url: str
