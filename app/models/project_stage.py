"""
ZenithX ERP — Project Stage Model
"""

from typing import Optional
from sqlalchemy import String, Integer, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base_entity import BaseEntity

class ProjectStage(BaseEntity):
    """
    Configurable stages for a project workflow (e.g. Lead, Survey, Measurement, Design).
    """
    __tablename__ = "project_stages"

    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True
    )
    
    business_template: Mapped[Optional[str]] = mapped_column(String(100), index=True)
    
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    sequence: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    def __repr__(self) -> str:
        return f"<ProjectStage {self.name} (Seq: {self.sequence})>"
