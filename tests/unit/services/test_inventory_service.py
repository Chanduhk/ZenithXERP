import pytest
from unittest.mock import Mock
from app.services.inventory_service import InventoryService
from app.models.inventory import InventoryItem, StockTransaction, TransactionType
from app.core.exceptions import ValidationError

@pytest.fixture
def mock_repo():
    return Mock()

@pytest.fixture
def service(mock_repo):
    return InventoryService(mock_repo)

def test_receive_stock_success(service, mock_repo):
    item = InventoryItem(id="item-1", company_id="comp-1", warehouse_id="wh-1", product_id="prod-1", quantity_on_hand=10.0)
    mock_repo.get_inventory_item.return_value = item
    
    mock_repo.record_transaction.side_effect = lambda txn: txn
    
    txn = service.receive_stock("comp-1", "wh-1", "prod-1", 5.0)
    
    assert item.quantity_on_hand == 15.0
    assert txn.transaction_type == TransactionType.IN
    assert txn.quantity == 5.0
    mock_repo.record_transaction.assert_called_once()

def test_receive_stock_negative_quantity(service, mock_repo):
    with pytest.raises(ValidationError, match="Quantity to receive must be positive"):
        service.receive_stock("comp-1", "wh-1", "prod-1", -5.0)

def test_consume_stock_success(service, mock_repo):
    item = InventoryItem(id="item-1", company_id="comp-1", warehouse_id="wh-1", product_id="prod-1", quantity_on_hand=20.0)
    mock_repo.get_inventory_item.return_value = item
    
    mock_repo.record_transaction.side_effect = lambda txn: txn
    
    txn = service.consume_stock("comp-1", "wh-1", "prod-1", 8.0)
    
    assert item.quantity_on_hand == 12.0
    assert txn.transaction_type == TransactionType.OUT
    assert txn.quantity == -8.0
    mock_repo.record_transaction.assert_called_once()

def test_consume_stock_insufficient(service, mock_repo):
    item = InventoryItem(id="item-1", company_id="comp-1", warehouse_id="wh-1", product_id="prod-1", quantity_on_hand=5.0)
    mock_repo.get_inventory_item.return_value = item
    
    with pytest.raises(ValidationError, match="Insufficient stock"):
        service.consume_stock("comp-1", "wh-1", "prod-1", 10.0)
