from sqlalchemy.orm import Session
"""
ZenithX ERP — Service Repository
"""

from app.database.session import DatabaseSession
from app.models.service import Service
from app.repositories.base_repository import BaseRepository

class ServiceRepository(BaseRepository[Service]):
    """Repository for Service data access."""

    def __init__(self, session: Session) -> None:
        super().__init__(Service, session)
