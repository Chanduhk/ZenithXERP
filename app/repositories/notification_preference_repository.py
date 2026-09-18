"""
ZenithX ERP — Notification Preference Repository
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.models.notification_preference import NotificationPreference
from app.repositories.base_repository import BaseRepository


class NotificationPreferenceRepository(BaseRepository[NotificationPreference]):
    """Data access for notification preferences."""

    def __init__(self, session: Session) -> None:
        super().__init__(NotificationPreference, session)

    def get_for_user(
        self, user_id: str, company_id: str
    ) -> list[NotificationPreference]:
        """Return all preferences for a user in a company."""
        return self._find_many(
            NotificationPreference.user_id == user_id,
            NotificationPreference.company_id == company_id,
        )

    def get_by_event(
        self, user_id: str, company_id: str, event_type: str
    ) -> Optional[NotificationPreference]:
        """Return preference for a specific event type."""
        return self._find_one(
            NotificationPreference.user_id == user_id,
            NotificationPreference.company_id == company_id,
            NotificationPreference.event_type == event_type,
        )

    def upsert(
        self,
        user_id: str,
        company_id: str,
        event_type: str,
        channel_in_app: bool = True,
        channel_email: bool = False,
        channel_whatsapp: bool = False,
    ) -> NotificationPreference:
        """Create or update a notification preference."""
        existing = self.get_by_event(user_id, company_id, event_type)
        if existing:
            existing.channel_in_app = channel_in_app  # type: ignore[assignment]
            existing.channel_email = channel_email  # type: ignore[assignment]
            existing.channel_whatsapp = channel_whatsapp  # type: ignore[assignment]
            return self.update(existing)

        pref = NotificationPreference(
            user_id=user_id,
            company_id=company_id,
            event_type=event_type,
            channel_in_app=channel_in_app,
            channel_email=channel_email,
            channel_whatsapp=channel_whatsapp,
        )
        return self.create(pref)
