"""
ZenithX ERP — AppSetting Model
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base_entity import BaseEntity


class AppSetting(BaseEntity):
    """ORM model for the ``app_settings`` table.

    Key-value settings store. Settings can be global (``company_id = NULL``)
    or company-specific.
    """

    __tablename__ = "app_settings"
    __table_args__ = (
        UniqueConstraint("key", "company_id", name="uq_setting_key_company"),
    )

    key: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True,
    )
    value: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
    )
    value_type: Mapped[str] = mapped_column(
        String(20), nullable=False, default="string",
        comment="Type hint for deserialization: string, int, bool, json",
    )
    category: Mapped[str] = mapped_column(
        String(50), nullable=False, default="general", index=True,
    )
    company_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=True, index=True,
        comment="NULL = global setting, otherwise company-specific",
    )
    description: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True,
    )
    is_system: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="0", nullable=False,
        comment="System settings cannot be modified by end users",
    )

    def get_typed_value(self) -> object:
        """Return the value cast to its declared type."""
        if self.value is None:
            return None
        if self.value_type == "int":
            return int(self.value)
        if self.value_type == "bool":
            return self.value.lower() in ("true", "1", "yes")
        if self.value_type == "json":
            import json
            return json.loads(self.value)
        return self.value

    def __repr__(self) -> str:
        return (
            f"<AppSetting(key={self.key!r}, category={self.category!r}, "
            f"company_id={self.company_id})>"
        )
