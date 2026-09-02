import pytest
from datetime import date
from unittest.mock import MagicMock
from app.services.labor_service import LaborService
from app.models.labor import LaborCategory, LaborLog
from app.core.exceptions import ValidationError, EntityNotFoundError

@pytest.fixture
def mock_category_repo():
    return MagicMock()

@pytest.fixture
def mock_log_repo():
    return MagicMock()

def test_create_labor_category(mock_category_repo, mock_log_repo):
    def mock_create(cat):
        cat.id = "cat1"
        return cat
    mock_category_repo.create.side_effect = mock_create
    
    service = LaborService(mock_category_repo, mock_log_repo)
    
    cat = service.create_labor_category("comp1", {
        "name": "Carpenter",
        "default_hourly_rate": 250.0
    })
    
    assert cat.id == "cat1"
    assert cat.name == "Carpenter"
    assert cat.default_hourly_rate == 250.0
    assert cat.company_id == "comp1"

def test_create_labor_category_missing_name(mock_category_repo, mock_log_repo):
    service = LaborService(mock_category_repo, mock_log_repo)
    with pytest.raises(ValidationError, match="name is required"):
        service.create_labor_category("comp1", {"default_hourly_rate": 100})

def test_log_labor_success(mock_category_repo, mock_log_repo):
    cat = LaborCategory()
    cat.id = "cat1"
    cat.company_id = "comp1"
    cat.default_hourly_rate = 300.0
    mock_category_repo.get_by_id.return_value = cat
    
    def mock_create_log(log):
        log.id = "log1"
        return log
    mock_log_repo.create.side_effect = mock_create_log
    
    service = LaborService(mock_category_repo, mock_log_repo)
    
    log = service.log_labor("comp1", {
        "project_id": "proj1",
        "labor_category_id": "cat1",
        "log_date": date.today(),
        "hours_worked": 8.0,
        "workers_count": 2
    })
    
    assert log.id == "log1"
    assert log.rate_applied == 300.0
    assert log.total_cost == 4800.0  # 300 * 8 * 2

def test_log_labor_missing_fields(mock_category_repo, mock_log_repo):
    service = LaborService(mock_category_repo, mock_log_repo)
    
    with pytest.raises(ValidationError, match="project_id is required"):
        service.log_labor("comp1", {"labor_category_id": "cat1", "log_date": date.today()})
        
    with pytest.raises(ValidationError, match="labor_category_id is required"):
        service.log_labor("comp1", {"project_id": "proj1", "log_date": date.today()})

def test_log_labor_category_not_found(mock_category_repo, mock_log_repo):
    mock_category_repo.get_by_id.return_value = None
    service = LaborService(mock_category_repo, mock_log_repo)
    
    with pytest.raises(EntityNotFoundError):
        service.log_labor("comp1", {
            "project_id": "proj1",
            "labor_category_id": "invalid",
            "log_date": date.today()
        })
