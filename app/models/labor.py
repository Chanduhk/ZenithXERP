"""
ZenithX ERP — Labor Models
"""

from typing import Optional
from datetime import date
from sqlalchemy import String, Date, ForeignKey, Float, Text, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base_entity import BaseEntity

class LaborCategory(BaseEntity):
    """
    Master data for types of labor (e.g. Carpenter, Plumber, Painter).
    """
    __tablename__ = "labor_categories"

    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("companies.id"), nullable=False, index=True)
    
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    default_hourly_rate: Mapped[float] = mapped_column(Float, default=0.0)
    default_daily_rate: Mapped[float] = mapped_column(Float, default=0.0)
    
    description: Mapped[Optional[str]] = mapped_column(Text)

    def __repr__(self) -> str:
        return f"<LaborCategory {self.name}>"

class LaborLog(BaseEntity):
    """
    Logs hours or days worked by a specific labor category on a project/task.
    """
    __tablename__ = "labor_logs"

    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("companies.id"), nullable=False, index=True)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), nullable=False, index=True)
    task_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("project_tasks.id"), index=True)
    labor_category_id: Mapped[str] = mapped_column(String(36), ForeignKey("labor_categories.id"), nullable=False, index=True)
    
    log_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    
    workers_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    hours_worked: Mapped[float] = mapped_column(Float, default=0.0)
    rate_applied: Mapped[float] = mapped_column(Float, default=0.0)
    
    # Pre-calculated cost: rate_applied * hours_worked (or daily rate logic)
    total_cost: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    
    notes: Mapped[Optional[str]] = mapped_column(Text)
    
    # Relationships
    project = relationship("Project")
    task = relationship("ProjectTask")
    category = relationship("LaborCategory")

    def __repr__(self) -> str:
        return f"<LaborLog {self.log_date} Cost:{self.total_cost}>"
