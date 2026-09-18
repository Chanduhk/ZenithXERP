"""
ZenithX ERP — Notification Preference Model
"""

from __future__ import annotations

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base_entity import BaseEntity


class NotificationPreference(BaseEntity):
    """ORM model for the ``notification_preferences`` table.

    Per-user, per-company preferences controlling which notification
    channels are enabled for each event type.
    """

    __tablename__ = "notification_preferences"

    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True,
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("api_users.id"), nullable=False, index=True,
    )
    event_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True,
        comment="Event key: payment_due, low_stock, email_sent, etc.",
    )
    channel_in_app: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="1", nullable=False,
    )
    channel_email: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="0", nullable=False,
    )
    channel_whatsapp: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="0", nullable=False,
    )

    def __repr__(self) -> str:
        return (
            f"<NotificationPreference(id={self.id}, user_id={self.user_id}, "
            f"event={self.event_type!r})>"
        )
