"""
ZenithX ERP — Quotation Model
"""

from typing import Optional, List
from datetime import date
from sqlalchemy import String, Date, Text, ForeignKey, Enum as SQLEnum, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.database.base_entity import BaseEntity

class DocumentType(enum.Enum):
    ESTIMATE = "estimate"
    BOQ = "boq"
    QUOTATION = "quotation"

class QuotationStatus(enum.Enum):
    DRAFT = "draft"
    SENT = "sent"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    CONVERTED_TO_INVOICE = "converted_to_invoice"
    EXPIRED = "expired"

class Quotation(BaseEntity):
    """
    Represents an Estimate, BOQ, or Quotation document.
    """
    __tablename__ = "quotations"

    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True
    )
    
    document_type: Mapped[DocumentType] = mapped_column(
        SQLEnum(DocumentType), 
        default=DocumentType.ESTIMATE, 
        nullable=False,
        index=True
    )
    
    document_number: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    original_document_number: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    status: Mapped[QuotationStatus] = mapped_column(
        SQLEnum(QuotationStatus), 
        default=QuotationStatus.DRAFT, 
        nullable=False,
        index=True
    )
    
    document_date: Mapped[date] = mapped_column(Date, nullable=False)
    valid_until: Mapped[Optional[date]] = mapped_column(Date)
    
    # Financials
    subtotal: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    tax_total: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    discount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    grand_total: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    
    terms_and_conditions: Mapped[Optional[str]] = mapped_column(Text)
    notes: Mapped[Optional[str]] = mapped_column(Text)

    # Relationships
    customer_id: Mapped[str] = mapped_column(String(36), ForeignKey("customers.id"), nullable=False, index=True)
    customer = relationship("Customer")
    
    project_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("projects.id"), index=True)
    project = relationship("Project", foreign_keys=[project_id])
    
    rooms: Mapped[List["QuotationRoom"]] = relationship(
        "QuotationRoom", 
        back_populates="quotation",
        cascade="all, delete-orphan",
        order_by="QuotationRoom.sort_order"
    )

    def __repr__(self) -> str:
        return f"<{self.document_type.name} {self.document_number} ({self.status.name})>"
