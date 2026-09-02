"""
ZenithX ERP — Role & Permission Models
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Boolean, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base_entity import BaseEntity


class Role(BaseEntity):
    """ORM model for the ``roles`` table.

    Roles are system-defined or custom. System roles (SUPER_ADMIN,
    ADMIN, etc.) cannot be deleted.
    """

    __tablename__ = "roles"

    name: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True,
    )
    display_name: Mapped[str] = mapped_column(
        String(100), nullable=False,
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
    )
    is_system_role: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="0", nullable=False,
    )
    hierarchy_level: Mapped[int] = mapped_column(
        Integer, default=4, server_default="4", nullable=False,
    )

    def __repr__(self) -> str:
        return (
            f"<Role(id={self.id}, name={self.name!r}, "
            f"system={self.is_system_role})>"
        )
