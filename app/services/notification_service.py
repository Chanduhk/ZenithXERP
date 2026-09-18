"""
ZenithX ERP — Notification Service

Central pipeline for generating and retrieving user notifications.
Evaluates per-user preferences before creating notifications.
"""

from __future__ import annotations

import logging
from typing import Optional

from app.models.notification import Notification
from app.repositories.notification_repository import NotificationRepository
from app.repositories.notification_preference_repository import NotificationPreferenceRepository
from app.repositories.api_user_repository import ApiUserRepository

logger = logging.getLogger("app.services.notification")

# Standard event types supported by preferences
SUPPORTED_EVENTS = [
    "invoice_created",
    "invoice_sent",
    "payment_received",
    "payment_due",
    "quotation_created",
    "quotation_converted",
    "low_stock",
    "email_sent",
    "email_failed",
    "whatsapp_sent",
    "whatsapp_failed",
    "integration_connected",
    "integration_disconnected",
]

class NotificationService:
    """Central notification pipeline."""

    def __init__(
        self,
        notif_repo: NotificationRepository,
        pref_repo: NotificationPreferenceRepository,
        api_user_repo: ApiUserRepository = None,
    ) -> None:
        self._notif_repo = notif_repo
        self._pref_repo = pref_repo
        self._api_user_repo = api_user_repo

    def get_unread_count(self, user_id: str, company_id: str) -> int:
        """Get number of unread notifications for a user."""
        return self._notif_repo.get_unread_count(user_id, company_id)

    def get_notifications(
        self, user_id: str, company_id: str, is_read: Optional[bool] = None, page: int = 1
    ) -> dict:
        """Get paginated notifications."""
        result = self._notif_repo.get_notifications(
            user_id, company_id, is_read=is_read, page=page, per_page=20
        )
        return {
            "items": result.items,
            "total": result.total,
            "page": result.page,
            "per_page": result.per_page,
            "total_pages": result.total_pages,
        }

    def mark_read(self, notification_id: str) -> bool:
        """Mark a single notification as read."""
        return self._notif_repo.mark_read(notification_id)

    def mark_all_read(self, user_id: str, company_id: str) -> int:
        """Mark all notifications as read for a user."""
        return self._notif_repo.mark_all_read(user_id, company_id)

    def emit_event(
        self,
        company_id: str,
        user_id: str,
        event_type: str,
        title: str,
        message: str,
        severity: str = "info",
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None,
        action_url: Optional[str] = None,
    ) -> None:
        """Emit a business event and generate a notification if preferences allow."""
        # 1. Check preference
        pref = self._pref_repo.get_by_event(user_id, company_id, event_type)
        
        # If no explicit preference exists, default to in-app only for known events
        in_app_enabled = True
        if pref:
            in_app_enabled = pref.channel_in_app

        if not in_app_enabled:
            logger.debug("Skipping notification for %s due to preference", event_type)
            return

        priority = 2
        if severity in ("error", "critical"):
            priority = 1
            
        if not action_url and entity_type and entity_id:
            # Generate default action URLs based on entity
            if entity_type == "invoice":
                action_url = f"/app/invoices/{entity_id}"
            elif entity_type == "quotation":
                action_url = f"/app/quotations/{entity_id}"

        # Create in-app notification
        notif = Notification(
            company_id=company_id,
            user_id=user_id,
            title=title,
            message=message,
            notification_type=severity,
            severity=severity,
            entity_type=entity_type,
            entity_id=entity_id,
            source_module=event_type,
            priority=priority,
            action_url=action_url,
        )
        self._notif_repo.create(notif)
        
        # NOTE: If we wanted to route 'email' or 'whatsapp' channels directly 
        # from preferences without going through the Share PDF manual flow, 
        # we would interact with CommunicationService here.
        # But per requirements, the notification preferences are for In-App (MVP focus).

    def broadcast_event(
        self,
        company_id: str,
        event_type: str,
        title: str,
        message: str,
        severity: str = "info",
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None,
        action_url: Optional[str] = None,
    ) -> None:
        """Broadcast an event to all active API users associated with a company."""
        if not self._api_user_repo:
            logger.warning("broadcast_event called but api_user_repo not injected.")
            return

        # We will iterate through all API users and check if they have access to the company.
        # This is a bit inefficient for huge numbers of users, but perfectly fine for ERP context.
        # Let's get all active users.
        try:
            # We don't have a get_by_company method on ApiUserRepository currently.
            # We can use the DatabaseSession via repository to query it.
            from app.models.api_user import ApiUser, ApiUserCompanyAccess
            users = (
                self._api_user_repo._session.query(ApiUser)
                .join(ApiUserCompanyAccess, ApiUser.id == ApiUserCompanyAccess.api_user_id)
                .filter(ApiUserCompanyAccess.company_id == company_id)
                .filter(ApiUser.is_active == True)
                .all()
            )
            for user in users:
                self.emit_event(
                    company_id=company_id,
                    user_id=user.id,
                    event_type=event_type,
                    title=title,
                    message=message,
                    severity=severity,
                    entity_type=entity_type,
                    entity_id=entity_id,
                    action_url=action_url,
                )
        except Exception as e:
            logger.error(f"Failed to broadcast event {event_type} for company {company_id}: {e}")

    # ── Preferences ─────────────────────────────────────────────────────

    def get_preferences(self, user_id: str, company_id: str) -> list[dict]:
        """Get all preferences, padding missing ones with defaults."""
        existing_prefs = self._pref_repo.get_for_user(user_id, company_id)
        pref_map = {p.event_type: p for p in existing_prefs}

        result = []
        for event in SUPPORTED_EVENTS:
            p = pref_map.get(event)
            result.append({
                "event_type": event,
                "channel_in_app": p.channel_in_app if p else True,
                "channel_email": p.channel_email if p else False,
                "channel_whatsapp": p.channel_whatsapp if p else False,
            })
        return result

    def update_preference(
        self,
        user_id: str,
        company_id: str,
        event_type: str,
        channel_in_app: bool,
        channel_email: bool,
        channel_whatsapp: bool,
    ) -> None:
        """Update a specific event preference."""
        self._pref_repo.upsert(
            user_id,
            company_id,
            event_type,
            channel_in_app,
            channel_email,
            channel_whatsapp,
        )
