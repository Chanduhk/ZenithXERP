"""
ZenithX ERP — Project Task Model
"""

from typing import Optional, List
from datetime import date
from sqlalchemy import String, Date, ForeignKey, Enum as SQLEnum, Text, Float, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.database.base_entity import BaseEntity

class TaskStatus(enum.Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    ON_HOLD = "on_hold"
    DONE = "done"

class TaskPriority(enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class DependencyType(enum.Enum):
    FINISH_TO_START = "finish_to_start"
    START_TO_START = "start_to_start"
    FINISH_TO_FINISH = "finish_to_finish"
    START_TO_FINISH = "start_to_finish"

class TaskDependency(BaseEntity):
    """
    Defines a dependency between two tasks.
    """
    __tablename__ = "task_dependencies"

    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("companies.id"), nullable=False, index=True)
    
    predecessor_id: Mapped[str] = mapped_column(String(36), ForeignKey("project_tasks.id"), nullable=False)
    successor_id: Mapped[str] = mapped_column(String(36), ForeignKey("project_tasks.id"), nullable=False)
    
    dependency_type: Mapped[DependencyType] = mapped_column(
        SQLEnum(DependencyType), 
        default=DependencyType.FINISH_TO_START, 
        nullable=False
    )
    lag_days: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

class ProjectTask(BaseEntity):
    """
    A unit of work within a project.
    """
    __tablename__ = "project_tasks"

    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("companies.id"), nullable=False, index=True)
    project_id: Mapped[str] = mapped_column(String(36), ForeignKey("projects.id"), nullable=False, index=True)
    stage_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("project_stages.id"), index=True)
    
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    
    status: Mapped[TaskStatus] = mapped_column(SQLEnum(TaskStatus), default=TaskStatus.TODO, nullable=False, index=True)
    priority: Mapped[TaskPriority] = mapped_column(SQLEnum(TaskPriority), default=TaskPriority.MEDIUM, nullable=False)
    
    # Scheduling
    start_date: Mapped[Optional[date]] = mapped_column(Date)
    end_date: Mapped[Optional[date]] = mapped_column(Date)
    actual_start_date: Mapped[Optional[date]] = mapped_column(Date)
    actual_end_date: Mapped[Optional[date]] = mapped_column(Date)
    
    completion_percentage: Mapped[float] = mapped_column(Float, default=0.0)
    
    # Assignments (User IDs can be mapped later, or use raw ID strings for now)
    assigned_to_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"))
    
    # Relationships
    project = relationship("Project", back_populates="tasks")
    stage = relationship("ProjectStage")
    assignee = relationship("User")
    
    # Dependencies where this task is the predecessor (it blocks others)
    successors: Mapped[List["TaskDependency"]] = relationship(
        "TaskDependency", 
        foreign_keys="TaskDependency.predecessor_id",
        cascade="all, delete-orphan"
    )
    
    # Dependencies where this task is the successor (it is blocked by others)
    predecessors: Mapped[List["TaskDependency"]] = relationship(
        "TaskDependency", 
        foreign_keys="TaskDependency.successor_id",
        cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<ProjectTask {self.name} ({self.status.name})>"
