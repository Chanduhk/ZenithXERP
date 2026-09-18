"""
ZenithX ERP — Notifications API Router
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.dependencies import get_current_user, get_company_context, get_container
from app.api.schemas.integration import ActionResponse
from app.api.schemas.notification import (
    NotificationPaginatedResponse,
    UnreadCountResponse,
    NotificationPreferenceResponse,
    UpdatePreferenceRequest,
)
from app.core.di_container import DIContainer
from app.models.api_user import ApiUser
from app.services.notification_service import NotificationService

router = APIRouter(tags=["Notifications"])


def get_notification_service(
    container: DIContainer = Depends(get_container),
) -> NotificationService:
    return container.resolve(NotificationService)


@router.get("/", response_model=NotificationPaginatedResponse)
def get_notifications(
    is_read: Optional[bool] = Query(None, description="Filter by read status"),
    page: int = Query(1, ge=1),
    company_id: str = Depends(get_company_context),
    current_user: ApiUser = Depends(get_current_user),
    service: NotificationService = Depends(get_notification_service),
):
    """Get paginated notifications."""
    return service.get_notifications(
        user_id=current_user.id,
        company_id=company_id,
        is_read=is_read,
        page=page,
    )


@router.get("/unread-count", response_model=UnreadCountResponse)
def get_unread_count(
    company_id: str = Depends(get_company_context),
    current_user: ApiUser = Depends(get_current_user),
    service: NotificationService = Depends(get_notification_service),
):
    """Get unread notification count for the bell badge."""
    count = service.get_unread_count(
        user_id=current_user.id,
        company_id=company_id,
    )
    return UnreadCountResponse(count=count)


@router.post("/{notification_id}/read", response_model=ActionResponse)
def mark_read(
    notification_id: str,
    company_id: str = Depends(get_company_context),
    current_user: ApiUser = Depends(get_current_user),
    service: NotificationService = Depends(get_notification_service),
):
    """Mark a single notification as read."""
    success = service.mark_read(notification_id)
    if not success:
        raise HTTPException(status_code=404, detail="Notification not found")
    return ActionResponse(success=True)


@router.post("/mark-all-read", response_model=ActionResponse)
def mark_all_read(
    company_id: str = Depends(get_company_context),
    current_user: ApiUser = Depends(get_current_user),
    service: NotificationService = Depends(get_notification_service),
):
    """Mark all notifications as read."""
    count = service.mark_all_read(
        user_id=current_user.id,
        company_id=company_id,
    )
    return ActionResponse(success=True, status=f"Marked {count} read")


@router.get("/preferences", response_model=List[NotificationPreferenceResponse])
def get_preferences(
    company_id: str = Depends(get_company_context),
    current_user: ApiUser = Depends(get_current_user),
    service: NotificationService = Depends(get_notification_service),
):
    """Get user notification preferences."""
    return service.get_preferences(
        user_id=current_user.id,
        company_id=company_id,
    )


@router.put("/preferences", response_model=ActionResponse)
def update_preference(
    payload: UpdatePreferenceRequest,
    company_id: str = Depends(get_company_context),
    current_user: ApiUser = Depends(get_current_user),
    service: NotificationService = Depends(get_notification_service),
):
    """Update a specific notification preference."""
    service.update_preference(
        user_id=current_user.id,
        company_id=company_id,
        event_type=payload.event_type,
        channel_in_app=payload.channel_in_app,
        channel_email=payload.channel_email,
        channel_whatsapp=payload.channel_whatsapp,
    )
    return ActionResponse(success=True)
