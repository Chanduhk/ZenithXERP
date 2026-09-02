"""
ZenithX ERP — User Model

Represents a system user who can be assigned roles
and access companies.
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base_entity import BaseEntity


class User(BaseEntity):
    """ORM model for the ``users`` table.

    Stores profile information and role assignments.
    """

    __tablename__ = "users"

    # ── Profile ─────────────────────────────────────────────────────────
    username: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True,
    )
    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True,
    )
    first_name: Mapped[str] = mapped_column(
        String(100), nullable=False, default="",
    )
    last_name: Mapped[str] = mapped_column(
        String(100), nullable=False, default="",
    )
    display_name: Mapped[Optional[str]] = mapped_column(
        String(150), nullable=True,
    )
    avatar_path: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True,
    )

    # ── Role ────────────────────────────────────────────────────────────
    role_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("roles.id"), nullable=True, index=True,
    )

    # ── Status ──────────────────────────────────────────────────────────
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="1", nullable=False,
    )

    # ── Notes ───────────────────────────────────────────────────────────
    notes: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
    )

    # ── Relationships (loaded lazily) ───────────────────────────────────
    companies = relationship(
        "UserCompany",
        back_populates="user",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    @property
    def full_name(self) -> str:
        """Return the user's full name."""
        parts = [self.first_name, self.last_name]
        return " ".join(p for p in parts if p).strip() or self.username

    def __repr__(self) -> str:
        return (
            f"<User(id={self.id}, username={self.username!r}, "
            f"email={self.email!r}, active={self.is_active})>"
        )
