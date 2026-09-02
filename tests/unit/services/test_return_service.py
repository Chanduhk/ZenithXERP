import pytest
from unittest.mock import Mock, MagicMock
from app.services.inventory_service import InventoryService
from app.models.inventory import TransactionType

@pytest.fixture
def mock_inventory_repo():
    return Mock()

@pytest.fixture
def inventory_service(mock_inventory_repo):
    return InventoryService(mock_inventory_repo)

def test_vendor_return_decreases_inventory(inventory_service, mock_inventory_repo):
    # Setup mock vendor return data
    company_id = "comp-1"
    data = {
        "vendor_id": "vend-1",
        "vendor_bill_id": "bill-1",
        "return_number": "RET-001",
        "return_date": "2024-01-01",
        "status": "completed",
        "items": [
            {
                "product_id": "prod-1",
                "quantity": 5.0,
                "unit_price": 100.0,
                "tax_rate": 18.0
            }
        ]
    }
    
    mock_bill = Mock()
    mock_bill.vendor_id = "vend-1"
    mock_bill_item = Mock()
    mock_bill_item.product_id = "prod-1"
    mock_bill_item.quantity = 10.0
    mock_bill_item.is_deleted = False
    mock_bill.items = [mock_bill_item]
    mock_inventory_repo.get_vendor_bill.return_value = mock_bill
    mock_inventory_repo.get_vendor_returns.return_value = []
    
    mock_product = Mock()
    mock_product.id = "prod-1"
    mock_product.track_inventory = True
    mock_inventory_repo.get_product.return_value = mock_product
    
    mock_warehouse = Mock()
    mock_warehouse.id = "wh-1"
    mock_inventory_repo.get_default_warehouse.return_value = mock_warehouse
    
    mock_inv_item = Mock()
    mock_inv_item.id = "inv-item-1"
    mock_inv_item.quantity_on_hand = 15.0
    mock_inventory_repo.get_inventory_item.return_value = mock_inv_item

    def flush_side_effect(vr):
        vr.id = "ret-1"
    mock_inventory_repo.flush_vendor_return.side_effect = flush_side_effect
    
    # Run the service method
    result = inventory_service.create_vendor_return(company_id, data)
    
    # Verify stock deduction
    mock_inventory_repo.adjust_product_stock.assert_called_once_with("prod-1", -5.0)
    mock_inventory_repo.record_transaction_no_commit.assert_called_once()
    
    call_args = mock_inventory_repo.record_transaction_no_commit.call_args[0][0]
    assert call_args.transaction_type == TransactionType.OUT
    assert call_args.quantity == -5.0
    
    assert result.id == "ret-1"

def test_vendor_return_cancel_restores_inventory(inventory_service, mock_inventory_repo):
    # Setup mock vendor return cancel
    mock_return = Mock()
    mock_return.id = "ret-1"
    mock_return.company_id = "comp-1"
    mock_return.return_number = "RET-001"
    mock_return.status = "posted"
    
    mock_item = Mock()
    mock_item.product_id = "prod-1"
    mock_item.quantity = 5.0
    mock_item.is_deleted = False
    mock_return.items = [mock_item]
    
    mock_inventory_repo.get_vendor_return.return_value = mock_return
    
    mock_product = Mock()
    mock_product.id = "prod-1"
    mock_product.track_inventory = True
    mock_inventory_repo.get_product.return_value = mock_product
    
    mock_warehouse = Mock()
    mock_warehouse.id = "wh-1"
    mock_inventory_repo.get_default_warehouse.return_value = mock_warehouse
    
    mock_inv_item = Mock()
    mock_inv_item.id = "inv-item-1"
    mock_inv_item.quantity_on_hand = 10.0
    mock_inventory_repo.get_inventory_item.return_value = mock_inv_item
    
    # Run cancel
    result = inventory_service.cancel_vendor_return("ret-1")
    
    # Verify stock restoration
    mock_inventory_repo.adjust_product_stock.assert_called_once_with("prod-1", 5.0)
    mock_inventory_repo.record_transaction_no_commit.assert_called_once()
    
    call_args = mock_inventory_repo.record_transaction_no_commit.call_args[0][0]
    assert call_args.transaction_type == TransactionType.IN
    assert call_args.quantity == 5.0
    

