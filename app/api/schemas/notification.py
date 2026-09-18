"""
ZenithX ERP — Notification API Schemas
"""

from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field
from app.api.schemas.pagination import PaginatedResponse


class NotificationResponse(BaseModel):
    """Response representing a single notification."""

    id: str
    title: str
    message: str
    notification_type: str
    severity: str
    is_read: bool
    action_url: Optional[str]
    entity_type: Optional[str]
    entity_id: Optional[str]
    created_at: datetime
    
    class Config:
        orm_mode = True
        from_attributes = True


class NotificationPaginatedResponse(PaginatedResponse):
    """Paginated list of notifications."""
    
    items: List[NotificationResponse]


class UnreadCountResponse(BaseModel):
    """Response for unread notification count."""
    
    count: int


class NotificationPreferenceResponse(BaseModel):
    """Response for a single event preference."""
    
    event_type: str
    channel_in_app: bool
    channel_email: bool
    channel_whatsapp: bool


class UpdatePreferenceRequest(BaseModel):
    """Request to update a notification preference."""
    
    event_type: str = Field(..., description="The event identifier (e.g. invoice_created)")
    channel_in_app: bool
    channel_email: bool
    channel_whatsapp: bool
