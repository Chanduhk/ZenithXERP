"""
ZenithX ERP — License Model
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base_entity import BaseEntity


class License(BaseEntity):
    """ORM model for the ``licenses`` table.

    Stores license activation records, machine binding, and feature
    entitlements.
    """

    __tablename__ = "licenses"

    license_key: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True,
    )
    license_type: Mapped[str] = mapped_column(
        String(30), nullable=False, default="trial",
        comment="LicenseType enum value",
    )
    activation_method: Mapped[str] = mapped_column(
        String(30), nullable=False, default="license_key",
        comment="ActivationMethod enum value",
    )
    activated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    machine_id: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True,
        comment="Bound machine identifier (CPU, disk, etc.)",
    )
    device_name: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True,
    )
    features: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
        comment="JSON: feature entitlements {billing: true, inventory: false, ...}",
    )
    max_users: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True,
        comment="Maximum number of users allowed under this license",
    )
    max_companies: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True,
        comment="Maximum number of companies allowed",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="1", nullable=False,
    )
    deactivated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    deactivation_reason: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True,
    )

    @property
    def is_expired(self) -> bool:
        if self.expires_at is None:
            return False
        from datetime import timezone as tz
        return datetime.now(tz.utc) > self.expires_at

    @property
    def is_valid(self) -> bool:
        return self.is_active and not self.is_expired

    def __repr__(self) -> str:
        return (
            f"<License(id={self.id}, key={self.license_key!r}, "
            f"type={self.license_type!r}, active={self.is_active})>"
        )
