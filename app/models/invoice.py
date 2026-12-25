"""
ZenithX ERP — Invoice & GST Billing Models

Complete Indian GST billing system with support for:
- Tax Invoice, Proforma, Credit Note, Debit Note, Delivery Challan,
  Payment Receipt, Work Order
- Stage-wise billing for project-based businesses
- CGST/SGST/IGST/CESS tax components
- Payment tracking with multiple payment methods
- E-Way Bill architecture
"""

from __future__ import annotations

from typing import Optional, List
from datetime import date, datetime
from sqlalchemy import (
    String, Float, Integer, Boolean, Date, DateTime, Text,
    ForeignKey, Enum as SQLEnum, UniqueConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.database.base_entity import BaseEntity


# ── Enums ───────────────────────────────────────────────────────────────


class InvoiceType(enum.Enum):
    TAX_INVOICE = "tax_invoice"
    PROFORMA = "proforma"
    CREDIT_NOTE = "credit_note"
    DEBIT_NOTE = "debit_note"
    DELIVERY_CHALLAN = "delivery_challan"
    PAYMENT_RECEIPT = "payment_receipt"
    WORK_ORDER = "work_order"


class InvoiceStatus(enum.Enum):
    DRAFT = "draft"
    PENDING = "pending"
    SENT = "sent"
    PAID = "paid"
    PARTIALLY_PAID = "partially_paid"
    CANCELLED = "cancelled"
    OVERDUE = "overdue"
    POSTED = "posted"


class PaymentMethod(enum.Enum):
    CASH = "cash"
    UPI = "upi"
    BANK_TRANSFER = "bank_transfer"
    NEFT = "neft"
    RTGS = "rtgs"
    IMPS = "imps"
    CHEQUE = "cheque"
    CREDIT_CARD = "credit_card"
    DEBIT_CARD = "debit_card"
    WALLET = "wallet"


class BillingStageStatus(enum.Enum):
    PENDING = "pending"
    INVOICED = "invoiced"
    PAID = "paid"


# ── Invoice ─────────────────────────────────────────────────────────────


class Invoice(BaseEntity):
    """GST-compliant invoice document."""

    __tablename__ = "invoices"
    __table_args__ = (
        UniqueConstraint('company_id', 'invoice_number', name='uix_company_invoice_number'),
    )

    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True
    )

    # ── Document Identity ───────────────────────────────────────────
    invoice_number: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )
    original_document_number: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )
    invoice_type: Mapped[InvoiceType] = mapped_column(
        SQLEnum(InvoiceType), default=InvoiceType.TAX_INVOICE, nullable=False, index=True
    )
    status: Mapped[InvoiceStatus] = mapped_column(
        SQLEnum(InvoiceStatus), default=InvoiceStatus.DRAFT, nullable=False, index=True
    )

    # ── Dates ───────────────────────────────────────────────────────
    invoice_date: Mapped[date] = mapped_column(Date, nullable=False)
    due_date: Mapped[Optional[date]] = mapped_column(Date)

    # ── Parties ─────────────────────────────────────────────────────
    customer_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("customers.id"), nullable=False, index=True
    )
    customer = relationship("Customer")

    project_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("projects.id"), index=True
    )
    project = relationship("Project")

    quotation_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("quotations.id"), index=True
    )

    billing_stage_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("billing_stages.id"), index=True
    )

    original_invoice_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("invoices.id"), index=True
    )
    original_invoice = relationship("Invoice", remote_side="[Invoice.id]")

    # ── GST Fields ──────────────────────────────────────────────────
    place_of_supply: Mapped[Optional[str]] = mapped_column(String(100))
    is_inter_state: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reverse_charge: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # ── Financial Summary ───────────────────────────────────────────
    subtotal: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    discount_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    cgst_total: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    sgst_total: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    igst_total: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    cess_total: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    round_off: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    grand_total: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    amount_in_words: Mapped[Optional[str]] = mapped_column(String(500))
    amount_paid: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    balance_due: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    payment_terms: Mapped[str] = mapped_column(String(50), default="Net 30", nullable=False)

    # ── Additional Fields ───────────────────────────────────────────
    salesperson: Mapped[Optional[str]] = mapped_column(String(100))
    terms_and_conditions: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    reference_number: Mapped[Optional[str]] = mapped_column(String(100))

    # ── E-Way Bill ──────────────────────────────────────────────────
    eway_bill_number: Mapped[Optional[str]] = mapped_column(String(20))
    eway_bill_date: Mapped[Optional[date]] = mapped_column(Date)

    # ── Relationships ───────────────────────────────────────────────
    items: Mapped[List["InvoiceItem"]] = relationship(
        "InvoiceItem", back_populates="invoice",
        cascade="all, delete-orphan", order_by="InvoiceItem.sort_order"
    )
    payments: Mapped[List["Payment"]] = relationship(
        "Payment", back_populates="invoice",
        cascade="all, delete-orphan", order_by="Payment.payment_date"
    )

    def __repr__(self) -> str:
        return f"<Invoice {self.invoice_number} ({self.status.name})>"


# ── Invoice Item ────────────────────────────────────────────────────────


class InvoiceItem(BaseEntity):
    """A single line item on an invoice."""

    __tablename__ = "invoice_items"

    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True
    )
    invoice_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("invoices.id"), nullable=False, index=True
    )

    # ── Item Reference ──────────────────────────────────────────────
    product_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("products.id")
    )
    service_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("services.id")
    )
    description: Mapped[str] = mapped_column(String(500), nullable=False)

    # ── Quantity & Pricing ──────────────────────────────────────────
    quantity: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    unit: Mapped[str] = mapped_column(String(20), default="Nos", nullable=False)
    rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    discount_percent: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    discount_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    # ── Tax Codes ───────────────────────────────────────────────────
    hsn_code: Mapped[Optional[str]] = mapped_column(String(20))
    sac_code: Mapped[Optional[str]] = mapped_column(String(20))
    tax_rate: Mapped[float] = mapped_column(Float, default=18.0, nullable=False)

    # ── Tax Amounts (calculated) ────────────────────────────────────
    taxable_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    cgst_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    sgst_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    igst_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    cess_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    total: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # ── Relationships ───────────────────────────────────────────────
    invoice = relationship("Invoice", back_populates="items")
    product = relationship("Product")
    service = relationship("Service")

    def __repr__(self) -> str:
        return f"<InvoiceItem {self.description[:30]}>"


# ── Payment ─────────────────────────────────────────────────────────────


class Payment(BaseEntity):
    """Payment record against an invoice."""

    __tablename__ = "payments"

    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True
    )
    invoice_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("invoices.id"), nullable=False, index=True
    )

    payment_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    payment_method: Mapped[PaymentMethod] = mapped_column(
        SQLEnum(PaymentMethod), default=PaymentMethod.BANK_TRANSFER, nullable=False
    )
    reference_number: Mapped[Optional[str]] = mapped_column(String(100))
    remarks: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    # ── Relationships ───────────────────────────────────────────────
    invoice = relationship("Invoice", back_populates="payments")

    def __repr__(self) -> str:
        return f"<Payment ₹{self.amount} on {self.payment_date}>"


# ── Billing Stage (Stage-wise Billing) ──────────────────────────────────


class BillingStage(BaseEntity):
    """
    Represents a billing milestone for project-based invoicing.

    Example stages:
        Advance Payment (10%)
        Material Supply (30%)
        Work Completion (40%)
        Final Handover (20%)
    """

    __tablename__ = "billing_stages"

    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True
    )
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id"), nullable=False, index=True
    )

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    percentage: Mapped[float] = mapped_column(Float, nullable=False)
    amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    status: Mapped[BillingStageStatus] = mapped_column(
        SQLEnum(BillingStageStatus), default=BillingStageStatus.PENDING, nullable=False
    )

    invoice_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("invoices.id", use_alter=True, name="fk_billing_stages_invoice_id")
    )

    # ── Relationships ───────────────────────────────────────────────
    project = relationship("Project")

    def __repr__(self) -> str:
        return f"<BillingStage {self.name} ({self.percentage}%)>"


# ── E-Way Bill ──────────────────────────────────────────────────────────


class EWayBill(BaseEntity):
    """E-Way Bill document linked to an invoice."""

    __tablename__ = "eway_bills"

    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True
    )
    invoice_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("invoices.id"), nullable=False, index=True
    )

    eway_bill_number: Mapped[Optional[str]] = mapped_column(String(20))
    generated_date: Mapped[Optional[datetime]] = mapped_column(DateTime)
    valid_until: Mapped[Optional[datetime]] = mapped_column(DateTime)

    # Transport details
    transporter_id: Mapped[Optional[str]] = mapped_column(String(15))
    transporter_name: Mapped[Optional[str]] = mapped_column(String(200))
    vehicle_number: Mapped[Optional[str]] = mapped_column(String(20))
    transport_mode: Mapped[Optional[str]] = mapped_column(String(20))  # road, rail, air, ship
    distance_km: Mapped[Optional[int]] = mapped_column(Integer)

    # Addresses
    from_address: Mapped[Optional[str]] = mapped_column(Text)
    to_address: Mapped[Optional[str]] = mapped_column(Text)

    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)

    # ── Relationships ───────────────────────────────────────────────
    invoice = relationship("Invoice")

    def __repr__(self) -> str:
        return f"<EWayBill {self.eway_bill_number}>"


# ── Sales Return ────────────────────────────────────────────────────────


class SalesReturn(BaseEntity):
    """Customer return against a Sales Invoice."""
    __tablename__ = "sales_returns"

    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("companies.id"), nullable=False, index=True)
    customer_id: Mapped[str] = mapped_column(String(36), ForeignKey("customers.id"), nullable=False, index=True)
    invoice_id: Mapped[str] = mapped_column(String(36), ForeignKey("invoices.id"), nullable=False, index=True)
    return_number: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    return_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="posted", server_default="'posted'", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text)
    total_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    customer = relationship("Customer")
    invoice = relationship("Invoice")
    items: Mapped[List["SalesReturnItem"]] = relationship("SalesReturnItem", back_populates="sales_return", cascade="all, delete-orphan")


class SalesReturnItem(BaseEntity):
    """Line item on a sales return."""
    __tablename__ = "sales_return_items"

    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("companies.id"), nullable=False, index=True)
    sales_return_id: Mapped[str] = mapped_column(String(36), ForeignKey("sales_returns.id"), nullable=False, index=True)
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=False, index=True)
    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(20), default="Nos", nullable=False)
    rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    tax_rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    tax_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    total_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    sales_return = relationship("SalesReturn", back_populates="items")
    product = relationship("Product")
