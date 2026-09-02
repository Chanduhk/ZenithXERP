import pytest
from unittest.mock import MagicMock
from app.services.project_service import ProjectService
from app.models.project import Project, ProjectStatus
from app.core.exceptions import ValidationError, EntityNotFoundError

@pytest.fixture
def mock_project_repo():
    return MagicMock()

@pytest.fixture
def mock_site_repo():
    return MagicMock()

def test_create_project_success(mock_project_repo, mock_site_repo):
    mock_project_repo.get_by_project_code.return_value = None
    
    # Simulating returned object
    def mock_create(project):
        project.id = "proj1"
        return project
        
    mock_project_repo.create.side_effect = mock_create

    service = ProjectService(mock_project_repo, mock_site_repo)
    
    project_data = {
        "project_code": "PRJ-001",
        "name": "Luxury Villa",
        "customer_id": "cust1"
    }
    
    project = service.create_project("comp1", project_data)
    
    assert project.id == "proj1"
    assert project.project_code == "PRJ-001"
    assert project.name == "Luxury Villa"
    assert project.status == ProjectStatus.PLANNING

def test_create_project_missing_fields(mock_project_repo, mock_site_repo):
    service = ProjectService(mock_project_repo, mock_site_repo)
    
    with pytest.raises(ValidationError, match="project_code is required"):
        service.create_project("comp1", {"name": "Test"})
        
    with pytest.raises(ValidationError, match="name is required"):
        service.create_project("comp1", {"project_code": "PRJ-001"})

def test_create_project_duplicate_code(mock_project_repo, mock_site_repo):
    mock_project_repo.get_by_project_code.return_value = Project()
    service = ProjectService(mock_project_repo, mock_site_repo)
    
    with pytest.raises(ValidationError, match="already exists"):
        service.create_project("comp1", {
            "project_code": "PRJ-001",
            "name": "Luxury Villa",
            "customer_id": "cust1"
        })
