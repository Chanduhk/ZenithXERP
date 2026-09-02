"""
ZenithX ERP — Document Repository
"""

from typing import List
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models.document import Document
from app.core.exceptions import EntityNotFoundError

class DocumentRepository:
    """Repository for managing Document entities."""
    
    def __init__(self, session: Session):
        self._session = session
        
    def create(self, document: Document) -> Document:
        self._session.add(document)
        self._session.commit()
        self._session.refresh(document)
        return document
        
    def get_by_id(self, document_id: str) -> Document:
        doc = self._session.execute(
            select(Document).where(
                Document.id == document_id,
                Document.is_deleted == False
            )
        ).scalar_one_or_none()
        
        if not doc:
            raise EntityNotFoundError(f"Document '{document_id}' not found.")
        return doc
        
    def get_by_entity(self, company_id: str, entity_type: str, entity_id: str) -> List[Document]:
        return list(self._session.execute(
            select(Document).where(
                Document.company_id == company_id,
                Document.entity_type == entity_type,
                Document.entity_id == entity_id,
                Document.is_deleted == False
            ).order_by(Document.created_at.desc())
        ).scalars().all())
        
    def delete(self, document_id: str) -> None:
        doc = self.get_by_id(document_id)
        doc.is_deleted = True
        self._session.commit()
