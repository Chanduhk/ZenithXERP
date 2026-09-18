"""
ZenithX ERP — Product Model
"""

from __future__ import annotations

from typing import Optional
from sqlalchemy import Boolean, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base_entity import BaseEntity

class Product(BaseEntity):
    """ORM model for the ``products`` table.
    
    Represents physical inventory items (e.g., Plywood, Hardware, Cement).
    """
    __tablename__ = "products"

    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True,
    )
    
    # ── Basic Information ───────────────────────────────────────────────
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    sku: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    barcode: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    brand: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    manufacturer: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    manufacturer_part_number: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    rack_shelf_number: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    image_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    hsn_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    unit_of_measure: Mapped[str] = mapped_column(String(50), nullable=False, default="Nos")

    # ── Pricing & Tax ───────────────────────────────────────────────────
    purchase_price: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    selling_price: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    tax_rate: Mapped[float] = mapped_column(Float, nullable=False, default=18.0) # GST percentage
    tax_type: Mapped[str] = mapped_column(
        String(20), nullable=False, default="exclusive", comment="inclusive or exclusive"
    )

    # ── Inventory ────────────────────────────────────────────────────────
    track_inventory: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1", nullable=False)
    opening_stock: Mapped[float] = mapped_column(Float, nullable=False, default=0.0, server_default="0")
    current_stock: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    minimum_stock_level: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.0, server_default="0",
        comment="Alert threshold: notify when current_stock <= this value",
    )
    reorder_level: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    maximum_stock: Mapped[float] = mapped_column(Float, nullable=False, default=0.0, server_default="0")

    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="1", nullable=False,
    )

    # ── Relationships ───────────────────────────────────────────────────
    company = relationship("Company")

    def __repr__(self) -> str:
        return f"<Product(id={self.id}, name={self.name!r}, sku={self.sku!r})>"
