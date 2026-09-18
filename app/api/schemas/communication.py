"""
ZenithX ERP — Communication API Schemas
"""

from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field


class SendDocumentRequest(BaseModel):
    """Request to send a document via a provider."""

    provider: str = Field(..., description="gmail, outlook, smtp, whatsapp")
    document_type: str = Field(..., description="invoice, quotation")
    document_id: str = Field(..., description="UUID of the document")
    recipient: str = Field(..., description="Email address or phone number")
    subject: str = Field(..., description="Message subject")
    message: str = Field(..., description="Message body")


class ShareDocumentRequest(BaseModel):
    """Frontend-compatible document share request."""

    entity_type: str = Field(..., description="invoice or quotation")
    entity_id: str = Field(..., description="UUID of the invoice or quotation")
    channel: str = Field("email", description="email or whatsapp")
    recipient: str = Field(..., description="Email address or phone number")
    subject: Optional[str] = Field(None, description="Message subject")
    body: str = Field(..., description="Message body")
    pdf_base64: Optional[str] = Field(None, description="Optional pre-rendered PDF base64")


class CommunicationLogResponse(BaseModel):
    """Response representing a single communication attempt."""

    id: str
    provider: str
    direction: str
    document_type: Optional[str]
    document_id: Optional[str]
    recipient: str
    subject: Optional[str]
    status: str
    failure_reason: Optional[str]
    file_name: Optional[str]
    created_at: datetime
    
    class Config:
        orm_mode = True
        from_attributes = True
