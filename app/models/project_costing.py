"""
ZenithX ERP — Project Costing Model
"""

from typing import Optional
from datetime import date
from sqlalchemy import String, Date, Float, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base_entity import BaseEntity

class ProjectCost(BaseEntity):
    """
    Records actual expenditures incurred for a project.
    """
    __tablename__ = "project_costs"

    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True
    )
    
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id"), nullable=False, index=True
    )
    
    category: Mapped[str] = mapped_column(String(100), nullable=False) # e.g., Material, Labor, Subcontractor, Overhead
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    date_incurred: Mapped[date] = mapped_column(Date, nullable=False)
    
    vendor_name: Mapped[Optional[str]] = mapped_column(String(200))
    invoice_number: Mapped[Optional[str]] = mapped_column(String(100))
    description: Mapped[Optional[str]] = mapped_column(Text)

    def __repr__(self) -> str:
        return f"<ProjectCost {self.category} - {self.amount}>"
