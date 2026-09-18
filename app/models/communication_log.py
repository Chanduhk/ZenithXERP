"""
ZenithX ERP — Communication Log Model
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base_entity import BaseEntity


class CommunicationLog(BaseEntity):
    """ORM model for the ``communication_logs`` table.

    Records every outbound communication attempt (email, WhatsApp, etc.)
    for audit, history, and status tracking.
    """

    __tablename__ = "communication_logs"

    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True,
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False,
        comment="User who initiated the communication",
    )
    provider: Mapped[str] = mapped_column(
        String(30), nullable=False, index=True,
        comment="Provider key: whatsapp, gmail, outlook, smtp",
    )
    direction: Mapped[str] = mapped_column(
        String(10), nullable=False, default="outbound",
        comment="outbound or inbound",
    )
    document_type: Mapped[Optional[str]] = mapped_column(
        String(30), nullable=True,
        comment="invoice, quotation, or null for non-document messages",
    )
    document_id: Mapped[Optional[str]] = mapped_column(
        String(36), nullable=True, index=True,
        comment="FK to the related document",
    )
    recipient: Mapped[str] = mapped_column(
        String(255), nullable=False,
        comment="Email address or phone number",
    )
    subject: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="pending", index=True,
        comment="pending, sent, delivered, read, failed",
    )
    provider_ref_id: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True,
        comment="Provider's message/reference ID for tracking",
    )
    failure_reason: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
    )
    file_name: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True,
        comment="Name of attached PDF file",
    )
    file_size_bytes: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True,
    )

    def __repr__(self) -> str:
        return (
            f"<CommunicationLog(id={self.id}, provider={self.provider!r}, "
            f"recipient={self.recipient!r}, status={self.status!r})>"
        )
