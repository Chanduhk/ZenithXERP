"""
ZenithX ERP — Integration Connection Repository
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.models.integration_connection import IntegrationConnection
from app.repositories.base_repository import BaseRepository


class IntegrationRepository(BaseRepository[IntegrationConnection]):
    """Data access for integration connections."""

    def __init__(self, session: Session) -> None:
        super().__init__(IntegrationConnection, session)

    def get_by_company(self, company_id: str) -> list[IntegrationConnection]:
        """Return all integrations for a company."""
        return self._find_many(
            IntegrationConnection.company_id == company_id,
        )

    def get_by_provider(
        self, company_id: str, provider: str
    ) -> Optional[IntegrationConnection]:
        """Return a specific provider connection for a company."""
        return self._find_one(
            IntegrationConnection.company_id == company_id,
            IntegrationConnection.provider == provider,
        )

    def get_connected(self, company_id: str) -> list[IntegrationConnection]:
        """Return only connected integrations."""
        return self._find_many(
            IntegrationConnection.company_id == company_id,
            IntegrationConnection.status == "connected",
        )
