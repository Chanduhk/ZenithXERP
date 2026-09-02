"""
ZenithX ERP — Customer Model
"""

from __future__ import annotations

from typing import Optional
from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base_entity import BaseEntity

class Customer(BaseEntity):
    """ORM model for the ``customers`` table.
    
    Represents a client or business that purchases goods/services.
    """
    __tablename__ = "customers"

    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True,
    )
    
    # ── Basic Information ───────────────────────────────────────────────
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    display_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    customer_code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    contact_person: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    alternate_mobile: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    customer_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="business", comment="business or individual"
    )
    
    gstin: Mapped[Optional[str]] = mapped_column(String(15), nullable=True)
    pan: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)

    # ── Contact Information ─────────────────────────────────────────────
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    mobile: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    website: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # ── Billing Address ──────────────────────────────────────────────────
    billing_address_line1: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    billing_address_line2: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    billing_city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    billing_state: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    billing_country: Mapped[str] = mapped_column(String(100), nullable=False, default="India")
    billing_pincode: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)

    # ── Shipping Address ─────────────────────────────────────────────────
    shipping_same_as_billing: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1", nullable=False)
    shipping_address_line1: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    shipping_address_line2: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    shipping_city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    shipping_state: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    shipping_country: Mapped[str] = mapped_column(String(100), nullable=False, default="India")
    shipping_pincode: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)

    # ── Settings & Notes ─────────────────────────────────────────────────
    credit_limit: Mapped[Optional[float]] = mapped_column(nullable=True, default=0.0)
    credit_days: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    opening_balance: Mapped[float] = mapped_column(Float, nullable=False, default=0.0, server_default="0")
    payment_terms: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, default="Net 30")
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="1", nullable=False,
    )

    # ── Relationships ───────────────────────────────────────────────────
    company = relationship("Company")

    def __repr__(self) -> str:
        return f"<Customer(id={self.id}, name={self.name!r})>"
