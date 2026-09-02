"""
ZenithX ERP — Quotation Room Model
"""

from typing import Optional, List
from sqlalchemy import String, Text, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base_entity import BaseEntity

class QuotationRoom(BaseEntity):
    """
    Represents a specific room/area in an interior design BOQ/Quotation.
    """
    __tablename__ = "quotation_rooms"

    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True
    )

    quotation_id: Mapped[str] = mapped_column(String(36), ForeignKey("quotations.id"), nullable=False, index=True)
    quotation = relationship("Quotation", back_populates="rooms")
    
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    line_items: Mapped[List["QuotationLineItem"]] = relationship(
        "QuotationLineItem", 
        back_populates="room",
        cascade="all, delete-orphan",
        order_by="QuotationLineItem.sort_order"
    )

    def __repr__(self) -> str:
        return f"<QuotationRoom {self.name} (Quotation: {self.quotation_id})>"
