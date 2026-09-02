import pytest
import os
from unittest.mock import MagicMock
from app.services.document_service import DocumentService
from app.models.document import Document
from app.core.exceptions import ValidationError

@pytest.fixture
def mock_doc_repo():
    return MagicMock()

def test_upload_document_success(mock_doc_repo, tmp_path):
    # Create a dummy file for testing
    dummy_file = tmp_path / "test_drawing.pdf"
    dummy_file.write_text("dummy pdf content")
    file_path_str = str(dummy_file)
    
    def mock_create(doc):
        doc.id = "doc1"
        return doc
    mock_doc_repo.create.side_effect = mock_create
    
    service = DocumentService(mock_doc_repo)
    
    doc = service.upload_document(
        "comp1", 
        "Project", 
        "proj1", 
        file_path_str, 
        {"name": "Final Floor Plan", "category": "Drawing"}
    )
    
    assert doc.id == "doc1"
    assert doc.entity_type == "Project"
    assert doc.entity_id == "proj1"
    assert doc.name == "Final Floor Plan"
    assert doc.file_type == ".pdf"
    assert doc.category == "Drawing"
    assert doc.file_size > 0

def test_upload_document_file_not_found(mock_doc_repo):
    service = DocumentService(mock_doc_repo)
    
    with pytest.raises(ValidationError, match="File not found"):
        service.upload_document("comp1", "Project", "proj1", "C:/invalid/path.pdf", {"name": "Test"})

def test_upload_document_missing_name(mock_doc_repo, tmp_path):
    dummy_file = tmp_path / "test.pdf"
    dummy_file.write_text("content")
    
    service = DocumentService(mock_doc_repo)
    
    with pytest.raises(ValidationError, match="Document name is required"):
        service.upload_document("comp1", "Project", "proj1", str(dummy_file), {})
