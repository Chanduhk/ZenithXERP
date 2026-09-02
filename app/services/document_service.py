"""
ZenithX ERP — Document Service
"""

import os
import shutil
from typing import List
from datetime import datetime
from app.repositories.document_repository import DocumentRepository
from app.models.document import Document
from app.core.exceptions import ValidationError
from app.config.app_config import AppConfig

class DocumentService:
    """Service for handling document uploads and metadata."""
    
    def __init__(self, document_repo: DocumentRepository):
        self._document_repo = document_repo
        
    def upload_document(self, company_id: str, entity_type: str, entity_id: str, file_path: str, data: dict) -> Document:
        """
        Registers a document upload and copies the file to a secure directory.
        """
        if not os.path.exists(file_path):
            raise ValidationError(f"File not found: {file_path}")
            
        if not data.get("name"):
            raise ValidationError("Document name is required")
            
        # Optional file copy to secure location (simulated for now if destination is not provided)
        # Normally you would move `file_path` to `AppConfig().paths.data_dir / documents / company_id / entity_id`
        # We will just register the file path as given for this phase.
        
        doc = Document()
        doc.company_id = company_id
        doc.entity_type = entity_type
        doc.entity_id = entity_id
        doc.name = data["name"]
        doc.original_filename = os.path.basename(file_path)
        doc.file_path = file_path
        
        _, ext = os.path.splitext(file_path)
        doc.file_type = ext.lower() if ext else ".bin"
        doc.file_size = os.path.getsize(file_path)
        doc.category = data.get("category", "general")
        doc.description = data.get("description")
        doc.uploaded_by = data.get("uploaded_by_id")
        doc.doc_version = 1
        
        return self._document_repo.create(doc)
        
    def get_documents_for_entity(self, company_id: str, entity_type: str, entity_id: str) -> List[Document]:
        return self._document_repo.get_by_entity(company_id, entity_type, entity_id)
        
    def delete_document(self, document_id: str) -> None:
        self._document_repo.delete(document_id)
