"""
ZenithX ERP — Base ORM Entity

Provides ``BaseEntity``, the declarative base class for all SQLAlchemy
ORM models. Every model inherits from ``BaseEntity`` and automatically
receives:

    - ``id``: UUID primary key.
    - ``created_at``, ``updated_at``, ``deleted_at``: Timestamps.
    - ``is_deleted``: Soft delete flag.
    - ``created_by``, ``updated_by``: Audit fields.
    - ``sync_status``, ``version``: Offline-first synchronization tracking.

Usage:
    from app.database.base_entity import BaseEntity

    class User(BaseEntity):
        __tablename__ = "users"
        username = mapped_column(String(50), unique=True)
        ...
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import Boolean, DateTime, Integer, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class BaseEntity(DeclarativeBase):
    """Abstract base for all ZenithX ERP ORM models.

    Every concrete model MUST:
        1. Inherit from ``BaseEntity``.
        2. Define ``__tablename__``.
        3. Define its own columns and explicit ForeignKeys.
    """

    __abstract__ = True

    # ── Primary Key ─────────────────────────────────────────────────────
    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        comment="UUID primary key",
    )

    # ── Timestamps & Soft Delete ────────────────────────────────────────
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
        index=True,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        default=None,
    )
    is_deleted: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="0",
        nullable=False,
        index=True,
    )

    # ── Audit Trails ────────────────────────────────────────────────────
    created_by: Mapped[Optional[str]] = mapped_column(
        String(36),
        nullable=True,
        comment="UUID of the user who created this record",
    )
    updated_by: Mapped[Optional[str]] = mapped_column(
        String(36),
        nullable=True,
        comment="UUID of the user who last updated this record",
    )

    # ── Offline-First Synchronization ───────────────────────────────────
    sync_status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        server_default="pending",
        nullable=False,
        index=True,
        comment="pending, synced, conflict",
    )
    version: Mapped[int] = mapped_column(
        Integer,
        default=1,
        server_default="1",
        nullable=False,
        comment="Optimistic locking / sync version",
    )

    def mark_deleted(self) -> None:
        """Set the soft-delete flag and timestamp."""
        self.is_deleted = True  # type: ignore[assignment]
        self.deleted_at = datetime.now(timezone.utc)  # type: ignore[assignment]
        self.bump_version()

    def restore(self) -> None:
        """Unset the soft-delete flag."""
        self.is_deleted = False  # type: ignore[assignment]
        self.deleted_at = None  # type: ignore[assignment]
        self.bump_version()

    def bump_version(self) -> None:
        """Increment the optimistic-lock version and mark as pending sync."""
        if getattr(self, "version", None) is None:
            self.version = 1  # type: ignore[assignment]
        else:
            self.version += 1  # type: ignore[operator]
        self.sync_status = "pending"  # type: ignore[assignment]

    def mark_synced(self) -> None:
        """Mark this record as successfully synchronized."""
        self.sync_status = "synced"  # type: ignore[assignment]

    def mark_conflict(self) -> None:
        """Mark this record as having a sync conflict."""
        self.sync_status = "conflict"  # type: ignore[assignment]

    def to_dict(self) -> dict[str, Any]:
        """Serialize the model to a dictionary.

        Includes all column values. Relationships are NOT included.
        """
        result: dict[str, Any] = {}
        for column in self.__table__.columns:
            value = getattr(self, column.name, None)
            result[column.name] = value
        return result

    def update_from_dict(self, data: dict[str, Any]) -> None:
        """Update model attributes from a dictionary.

        Ignores protected fields (id, created_at, created_by).
        """
        protected_fields = {"id", "created_at", "created_by"}
        for key, value in data.items():
            if key in protected_fields:
                continue
            if hasattr(self, key):
                setattr(self, key, value)
        self.bump_version()

    def __repr__(self) -> str:
        """Readable string representation for debugging."""
        class_name = self.__class__.__name__
        pk = getattr(self, "id", "?")
        return f"<{class_name}(id={pk})>"
