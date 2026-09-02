"""
ZenithX ERP — SyncMetadata Model
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base_entity import BaseEntity


class SyncMetadata(BaseEntity):
    """ORM model for the ``sync_metadata`` table.

    Tracks the synchronization state of each table/entity type for
    the offline-first sync engine.
    """

    __tablename__ = "sync_metadata"

    table_name: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False, index=True,
    )
    last_sync_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
    last_sync_version: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False,
    )
    sync_direction: Mapped[str] = mapped_column(
        String(20), nullable=False, default="bidirectional",
        comment="SyncDirection enum value: upload, download, bidirectional",
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="idle",
        comment="idle, syncing, error",
    )
    records_synced: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False,
    )
    records_pending: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False,
    )
    records_conflicted: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False,
    )
    last_error: Mapped[Optional[str]] = mapped_column(
        String(500), nullable=True,
    )

    def __repr__(self) -> str:
        return (
            f"<SyncMetadata(table={self.table_name!r}, "
            f"status={self.status!r}, pending={self.records_pending})>"
        )
