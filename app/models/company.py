"""
ZenithX ERP — Company & UserCompany Models
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base_entity import BaseEntity


class Company(BaseEntity):
    """ORM model for the ``companies`` table.

    Stores all company master data including GST, bank, branding,
    and financial settings.
    """

    __tablename__ = "companies"

    # ── Basic Information ───────────────────────────────────────────────
    name: Mapped[str] = mapped_column(
        String(255), nullable=False, index=True,
    )
    legal_name: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True,
    )
    business_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="proprietorship",
    )
    industry: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True,
    )
    business_description: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
    )
    year_established: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True,
    )
    gstin: Mapped[Optional[str]] = mapped_column(
        String(15), unique=True, nullable=True, index=True,
    )
    pan: Mapped[Optional[str]] = mapped_column(
        String(10), nullable=True, index=True,
    )
    cin: Mapped[Optional[str]] = mapped_column(
        String(21), nullable=True,
    )

    # ── Contact Information ─────────────────────────────────────────────
    address_line1: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    address_line2: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    state: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    country: Mapped[str] = mapped_column(
        String(100), nullable=False, default="India",
    )
    pincode: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    alternate_phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    alternate_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    website: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    alternate_website: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # ── Bank Details ────────────────────────────────────────────────────
    bank_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    bank_branch: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    account_number: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    ifsc_code: Mapped[Optional[str]] = mapped_column(String(11), nullable=True)
    upi_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # ── Financial Settings ──────────────────────────────────────────────
    financial_year_start: Mapped[str] = mapped_column(
        String(10), nullable=False, default="04",
        comment="Month (01-12) when financial year starts",
    )
    currency: Mapped[str] = mapped_column(
        String(10), nullable=False, default="INR",
    )
    currency_symbol: Mapped[str] = mapped_column(
        String(5), nullable=False, default="₹",
    )
    date_format: Mapped[str] = mapped_column(
        String(20), nullable=False, default="DD/MM/YYYY",
    )
    time_format: Mapped[str] = mapped_column(
        String(20), nullable=False, default="12-hour",
    )
    language: Mapped[str] = mapped_column(
        String(50), nullable=False, default="English",
    )
    auto_backup: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, server_default="0",
    )
    invoice_prefix: Mapped[str] = mapped_column(
        String(20), nullable=False, default="INV",
    )
    quotation_prefix: Mapped[str] = mapped_column(
        String(20), nullable=False, default="QTN",
    )
    purchase_order_prefix: Mapped[str] = mapped_column(
        String(20), nullable=False, default="PO",
    )
    invoice_number_format: Mapped[str] = mapped_column(
        String(50), nullable=False, default="PREFIX_SEQ_FY_SHORT", server_default="PREFIX_SEQ_FY_SHORT",
    )
    quotation_number_format: Mapped[str] = mapped_column(
        String(50), nullable=False, default="PREFIX_SEQ_FY_SHORT", server_default="PREFIX_SEQ_FY_SHORT",
    )
    tax_settings: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
        comment="JSON: {gst_registered: bool, composition_scheme: bool, ...}",
    )
    invoice_terms_and_conditions: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
    )
    quotation_terms_and_conditions: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
    )
    thank_you_message: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
    )

    # ── Branding ────────────────────────────────────────────────────────
    logo_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    stamp_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    signature_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    brand_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    tagline: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    authorized_signatory: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    review: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    theme: Mapped[str] = mapped_column(
        String(20), nullable=False, default="auto",
    )
    accent_color: Mapped[str] = mapped_column(
        String(20), nullable=False, default="#2563EB",
    )

    # ── Status ──────────────────────────────────────────────────────────
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="1", nullable=False,
    )

    # ── Relationships ───────────────────────────────────────────────────
    users = relationship(
        "UserCompany",
        back_populates="company",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return (
            f"<Company(id={self.id}, name={self.name!r}, "
            f"gstin={self.gstin!r})>"
        )


class UserCompany(BaseEntity):
    """ORM model for the ``user_companies`` many-to-many junction table.

    Links users to companies and tracks which company is the user's default.
    """

    __tablename__ = "user_companies"
    __table_args__ = (
        UniqueConstraint("user_id", "company_id", name="uq_user_company"),
    )

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False, index=True,
    )
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True,
    )
    role_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("roles.id"), nullable=True, index=True,
        comment="Optional role override within this specific company",
    )
    is_default_company: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="0", nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="1", nullable=False,
    )

    # ── Relationships ───────────────────────────────────────────────────
    user = relationship("User", back_populates="companies")
    company = relationship("Company", back_populates="users")

    def __repr__(self) -> str:
        return (
            f"<UserCompany(user_id={self.user_id}, "
            f"company_id={self.company_id}, default={self.is_default_company})>"
        )
