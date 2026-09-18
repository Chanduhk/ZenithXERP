"""
ZenithX ERP — API Authentication Models

Models for isolated API access and company authorization.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base_entity import BaseEntity


class ApiUser(BaseEntity):
    """Isolated user model exclusively for API authentication.
    
    This provides a secure credential store for web and API interfaces.
    """
    __tablename__ = "api_users"

    username: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(255), unique=True, index=True, nullable=True)
    full_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1", nullable=False)

    # Security & Verification
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0", nullable=False)
    email_verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    token_version: Mapped[int] = mapped_column(Integer, default=1, server_default="1", nullable=False)

    # Relationships
    company_accesses = relationship(
        "ApiUserCompanyAccess",
        back_populates="api_user",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )


class ApiUserCompanyAccess(BaseEntity):
    """Junction table mapping API Users to ERP Companies."""
    __tablename__ = "api_user_company_access"
    __table_args__ = (
        UniqueConstraint("api_user_id", "company_id", name="uq_api_user_company"),
    )

    api_user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("api_users.id"), nullable=False, index=True
    )
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id"), nullable=False, index=True
    )

    # Relationships
    api_user = relationship("ApiUser", back_populates="company_accesses")
    
    # We do not define a backref on Company to preserve its absolute immutability,
    # but we can relate to it for querying.
    company = relationship("Company", viewonly=True)
