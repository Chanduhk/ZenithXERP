"""
ZenithX ERP — Quotation Line Item Model
"""

from typing import Optional
from sqlalchemy import String, Text, ForeignKey, Integer, Float, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.database.base_entity import BaseEntity

class LineItemType(enum.Enum):
    PRODUCT = "product"
    SERVICE = "service"
    CUSTOM = "custom"

class QuotationLineItem(BaseEntity):
    """
    Represents a specific material or service inside a room breakdown.
    """
    __tablename__ = "quotation_line_items"

    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True
    )

    room_id: Mapped[str] = mapped_column(String(36), ForeignKey("quotation_rooms.id"), nullable=False, index=True)
    room = relationship("QuotationRoom", back_populates="line_items")
    
    item_type: Mapped[LineItemType] = mapped_column(
        SQLEnum(LineItemType), 
        default=LineItemType.CUSTOM, 
        nullable=False
    )
    
    # Optional foreign keys to Master Data
    product_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("products.id"))
    product = relationship("Product")
    
    service_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("services.id"))
    service = relationship("Service")
    
    # Details
    description: Mapped[str] = mapped_column(Text, nullable=False)
    quantity: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    unit: Mapped[str] = mapped_column(String(20), nullable=False, default="Nos")
    
    # Financials
    unit_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False) # Actual cost to us
    markup_percentage: Mapped[float] = mapped_column(Float, default=0.0, nullable=False) # Profit margin %
    unit_price: Mapped[float] = mapped_column(Float, default=0.0, nullable=False) # Price charged to customer
    tax_rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    
    # Computed per line
    total: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    def __repr__(self) -> str:
        return f"<QuotationLineItem {self.description[:20]}...>"
