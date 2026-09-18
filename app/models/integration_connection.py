"""
ZenithX ERP — Integration Connection Model
"""

from __future__ import annotations

from typing import Optional
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base_entity import BaseEntity


class IntegrationConnection(BaseEntity):
    """ORM model for the ``integration_connections`` table.

    Stores provider connection configuration per company.
    Credentials/tokens are encrypted at rest and NEVER exposed to the frontend.
    """

    __tablename__ = "integration_connections"

    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True,
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False,
        comment="User who established the connection",
    )
    provider: Mapped[str] = mapped_column(
        String(30), nullable=False, index=True,
        comment="Provider key: whatsapp, gmail, outlook, smtp",
    )
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="disconnected",
        comment="connected, disconnected, error, expired, config_required",
    )
    account_identifier: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True,
        comment="Display label (email address, phone number) — NOT a credential",
    )
    encrypted_config: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
        comment="Fernet-encrypted JSON blob containing tokens/credentials",
    )
    token_expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True,
        comment="OAuth token expiry timestamp",
    )
    last_verified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True,
        comment="Last successful connection test timestamp",
    )
    metadata_json: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
        comment="Non-sensitive provider-specific metadata as JSON",
    )

    def __repr__(self) -> str:
        return (
            f"<IntegrationConnection(id={self.id}, company_id={self.company_id}, "
            f"provider={self.provider!r}, status={self.status!r})>"
        )
