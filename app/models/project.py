"""
ZenithX ERP — Project Model
"""

from typing import Optional, List
from datetime import date
from sqlalchemy import String, Date, Text, ForeignKey, Enum as SQLEnum, Float, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.database.base_entity import BaseEntity

class ProjectStatus(enum.Enum):
    PLANNING = "planning"
    IN_PROGRESS = "in_progress"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class ProjectPriority(enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class Project(BaseEntity):
    """
    Represents a project, which groups quotations, tasks, and billing.
    """
    __tablename__ = "projects"

    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True
    )
    
    name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    project_code: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    
    project_type: Mapped[Optional[str]] = mapped_column(String(100))
    business_template: Mapped[Optional[str]] = mapped_column(String(100))
    category: Mapped[Optional[str]] = mapped_column(String(100))
    
    status: Mapped[ProjectStatus] = mapped_column(
        SQLEnum(ProjectStatus), 
        default=ProjectStatus.PLANNING, 
        nullable=False
    )
    priority: Mapped[ProjectPriority] = mapped_column(
        SQLEnum(ProjectPriority), 
        default=ProjectPriority.MEDIUM, 
        nullable=False
    )
    
    start_date: Mapped[Optional[date]] = mapped_column(Date)
    end_date: Mapped[Optional[date]] = mapped_column(Date)
    actual_start: Mapped[Optional[date]] = mapped_column(Date)
    actual_end: Mapped[Optional[date]] = mapped_column(Date)

    # Financials
    budget: Mapped[float] = mapped_column(Float, default=0.0)
    expected_profit: Mapped[float] = mapped_column(Float, default=0.0)
    current_cost: Mapped[float] = mapped_column(Float, default=0.0)
    current_revenue: Mapped[float] = mapped_column(Float, default=0.0)
    completion_percentage: Mapped[float] = mapped_column(Float, default=0.0)

    # Relationships
    customer_id: Mapped[str] = mapped_column(String(36), ForeignKey("customers.id"), nullable=False, index=True)
    customer = relationship("Customer")
    
    quotation_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey("quotations.id", use_alter=True, name="fk_projects_quotation_id"),
        index=True,
    )
    quotation = relationship("Quotation", foreign_keys=[quotation_id])

    site_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("project_sites.id"), index=True)
    site = relationship("ProjectSite", back_populates="projects")
    
    tasks: Mapped[List["ProjectTask"]] = relationship("ProjectTask", back_populates="project", cascade="all, delete-orphan")

    current_stage_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("project_stages.id"))
    current_stage = relationship("ProjectStage")

    def __repr__(self) -> str:
        return f"<Project {self.project_code} - {self.name} (Status: {self.status.name})>"
