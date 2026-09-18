"""
ZenithX ERP — Notification Repository (Extended)
"""

from __future__ import annotations

from sqlalchemy import func, select, update as sa_update
from sqlalchemy.orm import Session

from app.models.notification import Notification
from app.repositories.base_repository import BaseRepository


class NotificationRepository(BaseRepository[Notification]):
    """Data access for in-app notifications."""

    def __init__(self, session: Session) -> None:
        super().__init__(Notification, session)

    def get_unread_count(self, user_id: str, company_id: str) -> int:
        """Return the count of unread notifications."""
        stmt = (
            select(func.count(Notification.id))
            .where(
                Notification.user_id == user_id,
                Notification.company_id == company_id,
                Notification.is_read == False,  # noqa: E712
                Notification.is_deleted == False,  # noqa: E712
            )
        )
        return self._session.execute(stmt).scalar() or 0

    def get_notifications(
        self,
        user_id: str,
        company_id: str,
        is_read: bool | None = None,
        page: int = 1,
        per_page: int = 20,
    ):
        """Return paginated notifications for a user in a company."""
        filters = {
            "user_id": user_id,
            "company_id": company_id,
        }
        if is_read is not None:
            filters["is_read"] = is_read
        return self.get_all(
            page=page,
            per_page=per_page,
            order_by=Notification.created_at.desc(),
            **filters,
        )

    def mark_read(self, notification_id: str) -> bool:
        """Mark a single notification as read."""
        entity = self.get_by_id(notification_id)
        if entity is None:
            return False
        entity.is_read = True  # type: ignore[assignment]
        try:
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        return True

    def mark_all_read(self, user_id: str, company_id: str) -> int:
        """Mark all unread notifications as read. Returns count updated."""
        try:
            stmt = (
                sa_update(Notification)
                .where(
                    Notification.user_id == user_id,
                    Notification.company_id == company_id,
                    Notification.is_read == False,  # noqa: E712
                    Notification.is_deleted == False,  # noqa: E712
                )
                .values(is_read=True)
            )
            result = self._session.execute(stmt)
            self._session.commit()
            return result.rowcount  # type: ignore[return-value]
        except Exception:
            self._session.rollback()
            raise
