import pytest
from datetime import date
from unittest.mock import MagicMock
from app.services.costing_service import CostingService
from app.models.project_costing import ProjectCost
from app.core.exceptions import ValidationError, EntityNotFoundError

@pytest.fixture
def mock_cost_repo():
    return MagicMock()

def test_add_cost_success(mock_cost_repo):
    def mock_create(cost):
        cost.id = "cost1"
        return cost
    mock_cost_repo.create.side_effect = mock_create
    
    service = CostingService(mock_cost_repo)
    
    cost = service.add_cost("comp1", {
        "project_id": "proj1",
        "category": "Material",
        "amount": 1500.0,
        "date_incurred": date.today(),
        "vendor_name": "ABC Suppliers"
    })
    
    assert cost.id == "cost1"
    assert cost.project_id == "proj1"
    assert cost.category == "Material"
    assert cost.amount == 1500.0

def test_add_cost_missing_fields(mock_cost_repo):
    service = CostingService(mock_cost_repo)
    
    with pytest.raises(ValidationError, match="project_id is required"):
        service.add_cost("comp1", {"category": "Material", "amount": 100})
        
    with pytest.raises(ValidationError, match="category is required"):
        service.add_cost("comp1", {"project_id": "proj1", "amount": 100})
        
    with pytest.raises(ValidationError, match="amount must be a positive number"):
        service.add_cost("comp1", {"project_id": "proj1", "category": "Material", "amount": -50})

def test_calculate_project_profitability(mock_cost_repo):
    mock_cost_repo.get_total_cost_by_project.return_value = 8000.0
    
    service = CostingService(mock_cost_repo)
    result = service.calculate_project_profitability("comp1", "proj1", 10000.0)
    
    assert result["actual_cost"] == 8000.0
    assert result["expected_revenue"] == 10000.0
    assert result["profit"] == 2000.0
    assert result["margin_percentage"] == 20.0
