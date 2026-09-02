"""
ZenithX ERP — Service Model
"""

from __future__ import annotations

from typing import Optional
from sqlalchemy import Boolean, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base_entity import BaseEntity

class Service(BaseEntity):
    """ORM model for the ``services`` table.
    
    Represents intangible offerings (e.g., Installation, Design Consultation, Labor).
    """
    __tablename__ = "services"

    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True,
    )
    
    # ── Basic Information ───────────────────────────────────────────────
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    sac_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    unit_of_measure: Mapped[str] = mapped_column(String(50), nullable=False, default="Hours")

    # ── Pricing & Tax ───────────────────────────────────────────────────
    cost_price: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    selling_price: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    tax_rate: Mapped[float] = mapped_column(Float, nullable=False, default=18.0) # GST percentage
    tax_type: Mapped[str] = mapped_column(
        String(20), nullable=False, default="exclusive", comment="inclusive or exclusive"
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="1", nullable=False,
    )

    # ── Relationships ───────────────────────────────────────────────────
    company = relationship("Company")

    def __repr__(self) -> str:
        return f"<Service(id={self.id}, name={self.name!r})>"
