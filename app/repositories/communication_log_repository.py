"""
ZenithX ERP — Communication Log Repository
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.communication_log import CommunicationLog
from app.repositories.base_repository import BaseRepository


class CommunicationLogRepository(BaseRepository[CommunicationLog]):
    """Data access for communication logs."""

    def __init__(self, session: Session) -> None:
        super().__init__(CommunicationLog, session)

    def get_by_document(
        self, document_type: str, document_id: str
    ) -> list[CommunicationLog]:
        """Return all communication logs for a specific document."""
        return self._find_many(
            CommunicationLog.document_type == document_type,
            CommunicationLog.document_id == document_id,
            order_by=CommunicationLog.created_at.desc(),
        )

    def get_by_company(
        self,
        company_id: str,
        page: int = 1,
        per_page: int = 25,
    ):
        """Return paginated communication logs for a company."""
        return self.get_all(
            page=page,
            per_page=per_page,
            company_id=company_id,
            order_by=CommunicationLog.created_at.desc(),
        )
