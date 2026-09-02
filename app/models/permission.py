"""
ZenithX ERP — Permission & RolePermission Models
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base_entity import BaseEntity


class Permission(BaseEntity):
    """ORM model for the ``permissions`` table.

    Granular permissions that can be assigned to roles.
    Each permission is identified by a unique ``code`` (e.g. ``"invoice.create"``).
    """

    __tablename__ = "permissions"

    code: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False, index=True,
    )
    name: Mapped[str] = mapped_column(
        String(150), nullable=False,
    )
    module: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True,
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
    )

    def __repr__(self) -> str:
        return f"<Permission(id={self.id}, code={self.code!r}, module={self.module!r})>"


class RolePermission(BaseEntity):
    """ORM model for the ``role_permissions`` many-to-many junction table."""

    __tablename__ = "role_permissions"
    __table_args__ = (
        UniqueConstraint("role_id", "permission_id", name="uq_role_permission"),
    )

    role_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("roles.id"), nullable=False, index=True,
    )
    permission_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("permissions.id"), nullable=False, index=True,
    )

    def __repr__(self) -> str:
        return (
            f"<RolePermission(role_id={self.role_id}, "
            f"permission_id={self.permission_id})>"
        )
