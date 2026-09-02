"""
ZenithX ERP — Document Model
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base_entity import BaseEntity


class Document(BaseEntity):
    """ORM model for the ``documents`` table.

    Centralized document/attachment storage. Any entity in the ERP
    can have documents attached via ``entity_type`` + ``entity_id``.
    """

    __tablename__ = "documents"

    name: Mapped[str] = mapped_column(
        String(255), nullable=False,
    )
    original_filename: Mapped[str] = mapped_column(
        String(255), nullable=False,
    )
    file_path: Mapped[str] = mapped_column(
        String(500), nullable=False,
    )
    file_type: Mapped[str] = mapped_column(
        String(20), nullable=False,
        comment="File extension (e.g. '.pdf', '.docx')",
    )
    mime_type: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True,
    )
    file_size: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0,
        comment="File size in bytes",
    )
    entity_type: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True,
        comment="Parent entity model name (e.g. 'Customer', 'Invoice')",
    )
    entity_id: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True,
        comment="Parent entity primary key or UUID",
    )
    category: Mapped[str] = mapped_column(
        String(50), nullable=False, default="general", index=True,
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
    )
    doc_version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1,
        comment="Document version for version history",
    )
    uploaded_by: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=True,
    )
    company_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=True, index=True,
    )
    checksum: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True,
        comment="SHA-256 hash for integrity verification",
    )
    tags: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
        comment="JSON array of searchable tags",
    )

    def __repr__(self) -> str:
        return (
            f"<Document(id={self.id}, name={self.name!r}, "
            f"entity={self.entity_type}#{self.entity_id})>"
        )
