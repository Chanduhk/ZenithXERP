import pytest
from unittest.mock import MagicMock
from app.models.quotation import Quotation, DocumentType
from app.models.quotation_room import QuotationRoom
from app.models.quotation_line_item import QuotationLineItem
from app.services.quotation_service import QuotationService

@pytest.fixture
def mock_quotation_repo():
    repo = MagicMock()
    # Provide a simple quotation object for get_quotation_with_details
    q = Quotation(id="q1", company_id="comp1", document_number="EST-001")
    q.rooms = []
    repo.get_quotation_with_details.return_value = q
    repo.create.return_value = q
    return repo

@pytest.fixture
def mock_project_repo():
    return MagicMock()

def test_create_quotation_success(mock_quotation_repo, mock_project_repo):
    mock_quotation_repo.get_by_document_number.return_value = None
    service = QuotationService(mock_quotation_repo, mock_project_repo)
    
    data = {"document_number": "EST-001"}
    q = service.create_quotation("comp1", data)
    assert q.document_number == "EST-001"
    mock_quotation_repo.create.assert_called_once()

def test_add_room(mock_quotation_repo, mock_project_repo):
    service = QuotationService(mock_quotation_repo, mock_project_repo)
    
    room = service.add_room("q1", "Living Room")
    assert room.name == "Living Room"
    assert room.sort_order == 0
    mock_quotation_repo.update.assert_called_once()
    
    # Check if the room was added to the quotation
    q = mock_quotation_repo.get_quotation_with_details.return_value
    assert len(q.rooms) == 1
    assert q.rooms[0] == room

def test_add_line_item_and_recalculate_totals(mock_quotation_repo, mock_project_repo):
    q = mock_quotation_repo.get_quotation_with_details.return_value
    room = QuotationRoom(id="room1", name="Kitchen", sort_order=0)
    q.rooms.append(room)
    
    service = QuotationService(mock_quotation_repo, mock_project_repo)
    
    # Add item with unit_cost and markup
    item1_data = {
        "description": "Tiles",
        "quantity": 100,
        "unit_cost": 50,
        "markup_percentage": 20, # price should be 60
        "tax_rate": 18
    }
    item1 = service.add_line_item("q1", "room1", item1_data)
    assert item1.unit_price == 60
    assert item1.total == 6000
    
    # Add another item with explicit unit_price
    item2_data = {
        "description": "Labor",
        "quantity": 1,
        "unit_price": 2000,
        "tax_rate": 0
    }
    item2 = service.add_line_item("q1", "room1", item2_data)
    assert item2.total == 2000
    
    # Check quotation totals
    # Subtotal = 6000 + 2000 = 8000
    # Tax = 18% of 6000 = 1080
    # Grand total = 8000 + 1080 = 9080
    assert q.subtotal == 8000
    assert q.tax_total == 1080
    assert q.grand_total == 9080
