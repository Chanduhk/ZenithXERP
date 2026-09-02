import pytest
from unittest.mock import MagicMock
from app.services.company_service import CompanyService
from app.schemas.company import CompanyCreateRequest, CompanyUpdateRequest
from app.core.exceptions import ValidationError, EntityNotFoundError
from sqlalchemy.exc import IntegrityError
from app.models.company import Company

@pytest.fixture
def mock_repo():
    return MagicMock()

@pytest.fixture
def service(mock_repo):
    return CompanyService(mock_repo)

def test_create_company_success(service, mock_repo):
    req = CompanyCreateRequest(name="Test Co", business_type="Retail", gstin="29GGGGG1314R9Z6")
    mock_repo.find_by_gstin.return_value = None
    
    mock_company = Company(id="123", name="Test Co")
    mock_repo.create.return_value = mock_company
    
    result = service.create_company(req)
    
    assert result.id == "123"
    mock_repo.create.assert_called_once()

def test_create_company_duplicate_gstin(service, mock_repo):
    req = CompanyCreateRequest(name="Test Co", gstin="29GGGGG1314R9Z6")
    mock_repo.find_by_gstin.return_value = Company(id="456", gstin="29GGGGG1314R9Z6")
    
    with pytest.raises(ValidationError) as exc:
        service.create_company(req)
    assert "already exists" in str(exc.value)

def test_create_company_integrity_error(service, mock_repo):
    req = CompanyCreateRequest(name="Test Co")
    mock_repo.create.side_effect = IntegrityError("msg", "params", "orig")
    
    with pytest.raises(ValidationError):
        service.create_company(req)

def test_update_company_not_found(service, mock_repo):
    req = CompanyUpdateRequest(name="Updated")
    mock_repo.get_by_id.return_value = None
    
    with pytest.raises(EntityNotFoundError):
        service.update_company("bad_id", req)

def test_soft_delete_company_success(service, mock_repo):
    mock_repo.get_by_id.return_value = Company(id="123")
    mock_repo.soft_delete.return_value = True
    
    assert service.soft_delete_company("123") is True
    mock_repo.soft_delete.assert_called_with("123")
