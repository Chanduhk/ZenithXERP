import pytest
from unittest.mock import Mock
from app.services.mrp_service import MRPService
from app.models.inventory import POStatus
from app.core.exceptions import ValidationError

@pytest.fixture
def mock_repo():
    return Mock()

@pytest.fixture
def service(mock_repo):
    return MRPService(mock_repo)

def test_generate_purchase_order_success(service, mock_repo):
    mock_repo.create_purchase_order.side_effect = lambda po: po
    
    items_data = [
        {"product_id": "prod-1", "quantity": 10.0, "unit_price": 50.0},
        {"product_id": "prod-2", "quantity": 5.0, "unit_price": 100.0}
    ]
    
    po = service.generate_purchase_order("comp-1", "vendor-1", items_data)
    
    assert po.company_id == "comp-1"
    assert po.vendor_id == "vendor-1"
    assert po.status == POStatus.DRAFT
    assert po.total_amount == 1000.0
    assert len(po.items) == 2
    assert po.items[0].product_id == "prod-1"
    assert po.items[0].total_price == 500.0
    
    mock_repo.create_purchase_order.assert_called_once()

def test_generate_purchase_order_empty_items(service, mock_repo):
    with pytest.raises(ValidationError, match="must contain at least one item"):
        service.generate_purchase_order("comp-1", "vendor-1", [])

def test_generate_purchase_order_negative_quantity(service, mock_repo):
    items_data = [
        {"product_id": "prod-1", "quantity": -10.0, "unit_price": 50.0}
    ]
    with pytest.raises(ValidationError, match="Item quantity must be positive"):
        service.generate_purchase_order("comp-1", "vendor-1", items_data)
