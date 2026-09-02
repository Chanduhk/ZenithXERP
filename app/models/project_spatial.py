"""
ZenithX ERP — Project Spatial Models (Floor, Zone, Room)
"""

from typing import Optional, List
from sqlalchemy import String, Integer, Float, Text, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
import enum

from app.database.base_entity import BaseEntity

class ZoneType(enum.Enum):
    KITCHEN = "kitchen"
    LIVING_ROOM = "living_room"
    BEDROOM = "bedroom"
    DINING = "dining"
    BALCONY = "balcony"
    EXTERIOR = "exterior"
    GARDEN = "garden"
    PARKING = "parking"
    OFFICE = "office"
    CUSTOM = "custom"

class ProjectFloor(BaseEntity):
    """
    Physical floor on a specific project site.
    """
    __tablename__ = "project_floors"

    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True
    )
    
    site_id: Mapped[str] = mapped_column(String(36), ForeignKey("project_sites.id"), nullable=False, index=True)
    site = relationship("ProjectSite")
    
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    sequence: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    rooms: Mapped[List["ProjectRoom"]] = relationship("ProjectRoom", back_populates="floor", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<ProjectFloor {self.name}>"

class ProjectRoom(BaseEntity):
    """
    Physical room inside a floor. This is distinct from QuotationRoom which is meant for estimating.
    """
    __tablename__ = "project_rooms"

    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True
    )
    
    floor_id: Mapped[str] = mapped_column(String(36), ForeignKey("project_floors.id"), nullable=False, index=True)
    floor = relationship("ProjectFloor", back_populates="rooms")
    
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    zone_type: Mapped[ZoneType] = mapped_column(
        SQLEnum(ZoneType), 
        default=ZoneType.CUSTOM, 
        nullable=False
    )
    
    length: Mapped[float] = mapped_column(Float, default=0.0)
    width: Mapped[float] = mapped_column(Float, default=0.0)
    height: Mapped[float] = mapped_column(Float, default=0.0)
    
    area: Mapped[float] = mapped_column(Float, default=0.0)
    volume: Mapped[float] = mapped_column(Float, default=0.0)
    
    notes: Mapped[Optional[str]] = mapped_column(Text)

    def __repr__(self) -> str:
        return f"<ProjectRoom {self.name} ({self.zone_type.name})>"
