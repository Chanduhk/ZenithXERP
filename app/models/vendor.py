"""
ZenithX ERP — Vendor Model
"""

from __future__ import annotations

from typing import Optional
from sqlalchemy import Boolean, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base_entity import BaseEntity

class Vendor(BaseEntity):
    """ORM model for the ``vendors`` table.
    
    Represents a supplier or contractor who provides goods/services.
    """
    __tablename__ = "vendors"

    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True,
    )
    
    # ── Basic Information ───────────────────────────────────────────────
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    display_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    vendor_code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    contact_person: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    alternate_mobile: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    vendor_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="supplier", comment="supplier or contractor"
    )
    
    gstin: Mapped[Optional[str]] = mapped_column(String(15), nullable=True)
    pan: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)

    # ── Contact Information ─────────────────────────────────────────────
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    mobile: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    website: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # ── Address ──────────────────────────────────────────────────────────
    address_line1: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    address_line2: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    state: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    country: Mapped[str] = mapped_column(String(100), nullable=False, default="India")
    pincode: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)

    # ── Settings & Notes ─────────────────────────────────────────────────
    payment_terms: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, default="Net 30")
    opening_balance: Mapped[float] = mapped_column(Float, nullable=False, default=0.0, server_default="0")
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="1", nullable=False,
    )

    # ── Relationships ───────────────────────────────────────────────────
    company = relationship("Company")

    def __repr__(self) -> str:
        return f"<Vendor(id={self.id}, name={self.name!r})>"
