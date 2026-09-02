import pytest
from unittest.mock import MagicMock
from app.services.task_service import TaskService
from app.models.project_task import ProjectTask, TaskStatus
from app.core.exceptions import ValidationError, EntityNotFoundError

@pytest.fixture
def mock_task_repo():
    return MagicMock()

@pytest.fixture
def mock_dep_repo():
    return MagicMock()

def test_create_task_success(mock_task_repo, mock_dep_repo):
    def mock_create(t):
        t.id = "task1"
        return t
    mock_task_repo.create.side_effect = mock_create
    
    service = TaskService(mock_task_repo, mock_dep_repo)
    
    task_data = {
        "name": "Plumbing Layout",
        "project_id": "proj1"
    }
    
    task = service.create_task("comp1", task_data)
    assert task.id == "task1"
    assert task.name == "Plumbing Layout"
    assert task.project_id == "proj1"
    assert task.status == TaskStatus.TODO
    assert task.company_id == "comp1"

def test_create_task_missing_fields(mock_task_repo, mock_dep_repo):
    service = TaskService(mock_task_repo, mock_dep_repo)
    
    with pytest.raises(ValidationError, match="Task name is required"):
        service.create_task("comp1", {"project_id": "proj1"})
        
    with pytest.raises(ValidationError, match="project_id is required"):
        service.create_task("comp1", {"name": "Test"})

def test_update_task_status_success(mock_task_repo, mock_dep_repo):
    existing_task = ProjectTask()
    existing_task.id = "task1"
    existing_task.company_id = "comp1"
    existing_task.status = TaskStatus.TODO
    
    mock_task_repo.get_by_id.return_value = existing_task
    def mock_update(t):
        return t
    mock_task_repo.update.side_effect = mock_update
    
    service = TaskService(mock_task_repo, mock_dep_repo)
    updated = service.update_task_status("comp1", "task1", TaskStatus.DONE)
    
    assert updated.status == TaskStatus.DONE
    assert updated.completion_percentage == 100.0

def test_update_task_status_not_found(mock_task_repo, mock_dep_repo):
    mock_task_repo.get_by_id.return_value = None
    service = TaskService(mock_task_repo, mock_dep_repo)
    
    with pytest.raises(EntityNotFoundError):
        service.update_task_status("comp1", "task1", TaskStatus.IN_PROGRESS)

def test_add_dependency_success(mock_task_repo, mock_dep_repo):
    pred = ProjectTask()
    pred.id = "pred1"
    pred.company_id = "comp1"
    
    succ = ProjectTask()
    succ.id = "succ1"
    succ.company_id = "comp1"
    
    mock_task_repo.get_by_id.side_effect = lambda tid: pred if tid == "pred1" else succ
    
    def mock_create_dep(d):
        d.id = "dep1"
        return d
    mock_dep_repo.create.side_effect = mock_create_dep
    
    service = TaskService(mock_task_repo, mock_dep_repo)
    dep = service.add_dependency("comp1", "pred1", "succ1")
    
    assert dep.id == "dep1"
    assert dep.predecessor_id == "pred1"
    assert dep.successor_id == "succ1"

def test_add_dependency_self_reference(mock_task_repo, mock_dep_repo):
    service = TaskService(mock_task_repo, mock_dep_repo)
    
    with pytest.raises(ValidationError, match="cannot depend on itself"):
        service.add_dependency("comp1", "task1", "task1")
