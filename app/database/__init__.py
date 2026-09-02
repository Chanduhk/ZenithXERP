"""
ZenithX ERP — Database Package

Provides the SQLAlchemy engine, session management, and declarative base
entity with synchronization and audit capabilities.
"""

from .base_entity import BaseEntity
from .engine import create_engine_factory
from .session import DatabaseSession

__all__ = ["BaseEntity", "DatabaseSession", "create_engine_factory"]
