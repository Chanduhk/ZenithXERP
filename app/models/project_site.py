"""
ZenithX ERP — Project Site Model
"""

from typing import Optional, List
from sqlalchemy import String, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base_entity import BaseEntity

class ProjectSite(BaseEntity):
    """
    Represents a physical location/site for a project.
    """
    __tablename__ = "project_sites"

    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True
    )
    
    site_code: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    address: Mapped[Optional[str]] = mapped_column(Text)
    
    latitude: Mapped[Optional[str]] = mapped_column(String(50))
    longitude: Mapped[Optional[str]] = mapped_column(String(50))
    maps_url: Mapped[Optional[str]] = mapped_column(Text)
    
    notes: Mapped[Optional[str]] = mapped_column(Text)

    # Relationships
    customer_id: Mapped[str] = mapped_column(String(36), ForeignKey("customers.id"), nullable=False, index=True)
    customer = relationship("Customer")
    
    manager_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"))
    manager = relationship("User", foreign_keys=[manager_id])

    projects: Mapped[List["Project"]] = relationship("Project", back_populates="site")

    def __repr__(self) -> str:
        return f"<ProjectSite {self.site_code} - {self.name}>"
