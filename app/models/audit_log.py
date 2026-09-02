"""
ZenithX ERP — AuditLog Model
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base_entity import BaseEntity


class AuditLog(BaseEntity):
    """ORM model for the ``audit_logs`` table.

    Records every significant action with before/after values for
    compliance, debugging, and undo/recovery support.
    """

    __tablename__ = "audit_logs"

    user_id: Mapped[Optional[str]] = mapped_column(
        String(36), nullable=True, index=True,
    )
    company_id: Mapped[Optional[str]] = mapped_column(
        String(36), nullable=True, index=True,
    )
    action: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True,
        comment="AuditAction enum value (e.g. 'create', 'login')",
    )
    entity_type: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, index=True,
        comment="Model/table name (e.g. 'User', 'Invoice')",
    )
    entity_id: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True,
        comment="Primary key or UUID of the affected entity",
    )
    old_value: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
        comment="JSON: previous state of changed fields",
    )
    new_value: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
        comment="JSON: new state of changed fields",
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
        comment="Human-readable description of the action",
    )
    ip_address: Mapped[Optional[str]] = mapped_column(
        String(45), nullable=True,
    )
    device_info: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True,
    )
    module: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, index=True,
        comment="Application module (e.g. 'auth', 'billing')",
    )

    def __repr__(self) -> str:
        return (
            f"<AuditLog(id={self.id}, action={self.action!r}, "
            f"entity={self.entity_type}#{self.entity_id})>"
        )
