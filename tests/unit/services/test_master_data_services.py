import pytest
from unittest.mock import MagicMock
from app.core.exceptions import ValidationError, IntegrityError
from app.models.customer import Customer
from app.models.product import Product
from app.services.customer_service import CustomerService
from app.services.product_service import ProductService

@pytest.fixture
def mock_customer_repo():
    repo = MagicMock()
    repo.find_by_email.return_value = None
    repo.find_by_gstin.return_value = None
    repo.create.side_effect = lambda c: c
    return repo

@pytest.fixture
def mock_product_repo():
    repo = MagicMock()
    repo.find_by_sku.return_value = None
    repo.create.side_effect = lambda p: p
    return repo

def test_create_customer_success(mock_customer_repo):
    service = CustomerService(mock_customer_repo)
    data = {"name": "Test Customer", "email": "test@test.com"}
    customer = service.create_customer("comp1", data)
    assert customer.name == "Test Customer"
    assert customer.email == "test@test.com"
    assert customer.company_id == "comp1"
    mock_customer_repo.create.assert_called_once()

def test_create_customer_missing_name(mock_customer_repo):
    service = CustomerService(mock_customer_repo)
    with pytest.raises(ValidationError):
        service.create_customer("comp1", {})

def test_create_customer_duplicate_email(mock_customer_repo):
    mock_customer_repo.find_by_email.return_value = Customer()
    service = CustomerService(mock_customer_repo)
    data = {"name": "Test", "email": "exists@test.com"}
    with pytest.raises(IntegrityError):
        service.create_customer("comp1", data)

def test_create_product_success(mock_product_repo):
    service = ProductService(mock_product_repo)
    data = {"name": "Test Product", "sku": "SKU-001"}
    product = service.create_product("comp1", data)
    assert product.name == "Test Product"
    assert product.sku == "SKU-001"
    mock_product_repo.create.assert_called_once()

def test_create_product_duplicate_sku(mock_product_repo):
    mock_product_repo.find_by_sku.return_value = Product()
    service = ProductService(mock_product_repo)
    data = {"name": "Test", "sku": "DUPE"}
    with pytest.raises(IntegrityError):
        service.create_product("comp1", data)
