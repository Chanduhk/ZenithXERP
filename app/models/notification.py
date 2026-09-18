"""
ZenithX ERP — Notification Model
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base_entity import BaseEntity


class Notification(BaseEntity):
    """ORM model for the ``notifications`` table.

    In-app notification system supporting success, warning, info, and
    error types with optional action URLs.
    """

    __tablename__ = "notifications"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("api_users.id"), nullable=False, index=True,
    )
    title: Mapped[str] = mapped_column(
        String(255), nullable=False,
    )
    message: Mapped[str] = mapped_column(
        Text, nullable=False,
    )
    notification_type: Mapped[str] = mapped_column(
        String(20), nullable=False, default="info", index=True,
        comment="NotificationType enum value: success, warning, info, error",
    )
    is_read: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="0", nullable=False, index=True,
    )
    action_url: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True,
        comment="Deep-link or navigation route when notification is clicked",
    )
    action_data: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
        comment="JSON payload for the action",
    )
    source_module: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True,
        comment="Module that generated this notification",
    )
    company_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=True, index=True,
    )
    priority: Mapped[int] = mapped_column(
        Integer, default=2, server_default="2", nullable=False,
        comment="0=critical, 1=high, 2=normal, 3=low",
    )
    entity_type: Mapped[Optional[str]] = mapped_column(
        String(30), nullable=True,
        comment="Related entity type: invoice, quotation, product, etc.",
    )
    entity_id: Mapped[Optional[str]] = mapped_column(
        String(36), nullable=True,
        comment="ID of the related entity for deep navigation",
    )
    severity: Mapped[str] = mapped_column(
        String(20), nullable=False, default="info",
        comment="info, success, warning, error, critical",
    )

    def __repr__(self) -> str:
        return (
            f"<Notification(id={self.id}, user_id={self.user_id}, "
            f"type={self.notification_type!r}, read={self.is_read})>"
        )
