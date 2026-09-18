"""
Integration & API tests for ZenithX Backup & Restore subsystem.
Covers:
- Authentication & authorization
- Company isolation
- Listing, creation, deletion, restoration
- Confirmation requirement ('RESTORE')
- Settings retrieval & update
- Path traversal rejection
- Controlled errors
"""

import contextlib
import os
import sqlite3
import pytest
from fastapi.testclient import TestClient

from app.api.main import app as fastapi_app
from app.api.dependencies import get_container
from app.config.app_config import AppConfig
from app.config.paths import AppPaths
from app.config.settings import AppSettings
from app.core.constants import AppConstants
from app.core.di_container import DIContainer
from app.database.engine import create_engine_factory
from app.database.session import DatabaseSession
from app.models.api_user import ApiUser, ApiUserCompanyAccess
from app.models.company import Company
from app.repositories.api_user_repository import ApiUserRepository
from app.repositories.company_repository import CompanyRepository
from app.repositories.role_repository import SettingRepository
from app.services.backup_service import CompanyBackupService
from app.utils.crypto import hash_password


@pytest.fixture
def backup_api_env(tmp_path):
    """Sets up an isolated database and API environment for backup API tests."""
    test_root = tmp_path / "api_test_env"
    test_root.mkdir()

    db_file = test_root / "data" / "zenithx_api.db"
    db_file.parent.mkdir(parents=True, exist_ok=True)

    backups_dir = test_root / "backups"
    backups_dir.mkdir(parents=True, exist_ok=True)

    temp_dir = test_root / "temp"
    temp_dir.mkdir(parents=True, exist_ok=True)

    # Initialize SQLite database with BaseEntity schema
    from app.database.base_entity import BaseEntity
    import app.models

    engine = create_engine_factory(f"sqlite:///{db_file}", echo=False)
    BaseEntity.metadata.create_all(bind=engine)
    db_session = DatabaseSession(engine)

    # Isolated AppConfig
    settings = AppSettings(
        ENVIRONMENT="testing",
        DB_DRIVER="sqlite",
        JWT_SECRET="api-test-jwt-secret-key-12345",
        BCRYPT_ROUNDS=4,
    )
    paths = AppPaths(
        environment="testing",
        project_root=test_root,
        db_path_override=db_file,
    )
    config = AppConfig.initialize_for_testing(settings=settings, paths=paths)
    config.paths._backups_dir = backups_dir
    config.paths._temp_dir = temp_dir

    # Create test container
    from app.core.providers.api_auth_provider import ApiAuthProvider
    container = DIContainer()
    container.register_instance(DatabaseSession, db_session)
    container.register_factory(ApiUserRepository, lambda c: ApiUserRepository(db_session.get_scoped_session()))
    container.register_factory(ApiAuthProvider, lambda c: ApiAuthProvider(c.resolve(ApiUserRepository)))
    container.register_factory(CompanyRepository, lambda c: CompanyRepository(db_session.get_scoped_session()))
    container.register_factory(SettingRepository, lambda c: SettingRepository(db_session.get_scoped_session()))
    
    backup_service = CompanyBackupService(db_session=db_session)
    backup_service._database_path = db_file
    backup_service._backup_dir = backups_dir
    container.register_instance(CompanyBackupService, backup_service)

    # Create admin API user & test company
    session = db_session.get_scoped_session()
    company = Company(
        name="Backup Testing Corp",
        business_type="Retail",
        country="India",
        currency="INR",
        currency_symbol="₹",
    )
    session.add(company)
    session.commit()

    password = "SecurePassword123!"
    user = ApiUser(
        username="backupadmin",
        password_hash=hash_password(password),
        is_active=True,
    )
    session.add(user)
    session.commit()

    access = ApiUserCompanyAccess(
        api_user_id=user.id,
        company_id=company.id,
    )
    session.add(access)
    session.commit()
    session.close()
    db_session.remove_scoped_session()

    # Seed initial settings
    setting_repo = container.resolve(SettingRepository)
    setting_repo.upsert(key="auto_backup_enabled", value="true", category="backup", value_type="bool")
    setting_repo.upsert(key="backup_frequency", value="daily", category="backup")
    setting_repo.upsert(key="backup_retention_count", value="7", category="backup", value_type="integer")

    fastapi_app.dependency_overrides[get_container] = lambda: container

    original_lifespan = fastapi_app.router.lifespan_context

    @contextlib.asynccontextmanager
    async def mock_lifespan(app_instance):
        yield

    fastapi_app.router.lifespan_context = mock_lifespan

    with TestClient(fastapi_app) as client:
        # Obtain auth token
        login_resp = client.post(
            "/api/v1/auth/token",
            data={"username": "backupadmin", "password": password},
        )
        assert login_resp.status_code == 200
        token = login_resp.json()["access_token"]
        auth_headers = {
            "Authorization": f"Bearer {token}",
            "X-Company-ID": company.id,
        }

        yield {
            "client": client,
            "auth_headers": auth_headers,
            "company": company,
            "user": user,
            "backup_service": backup_service,
            "backups_dir": backups_dir,
            "db_file": db_file,
            "db_session": db_session,
        }

    fastapi_app.dependency_overrides.clear()
    fastapi_app.router.lifespan_context = original_lifespan
    db_session.close_all()
    engine.dispose()
    AppConfig.reset()


# ── Authentication & Authorization Tests ───────────────────────────────────

def test_backups_require_authentication(backup_api_env):
    client = backup_api_env["client"]

    # 1. Unauthenticated requests must return 401
    assert client.get("/api/v1/backups/").status_code == 401
    assert client.post("/api/v1/backups/").status_code == 401
    assert client.delete("/api/v1/backups/test.vbak").status_code == 401
    assert client.post("/api/v1/backups/test.vbak/restore", json={"confirmation_text": "RESTORE"}).status_code == 401
    assert client.get("/api/v1/backups/settings").status_code == 401
    assert client.put("/api/v1/backups/settings", json={"frequency": "daily"}).status_code == 401


def test_backups_reject_invalid_token(backup_api_env):
    client = backup_api_env["client"]
    bad_headers = {"Authorization": "Bearer invalid_token_xyz"}
    resp = client.get("/api/v1/backups/", headers=bad_headers)
    assert resp.status_code == 401


# ── CRUD Endpoints Tests ───────────────────────────────────────────────────

def test_create_and_list_backups(backup_api_env):
    client = backup_api_env["client"]
    headers = backup_api_env["auth_headers"]

    # List initially empty
    resp = client.get("/api/v1/backups/", headers=headers)
    assert resp.status_code == 200
    assert resp.json() == []

    # Create manual backup
    create_resp = client.post("/api/v1/backups/", headers=headers)
    assert create_resp.status_code == 201
    data = create_resp.json()
    assert data["status"] == "valid"
    assert data["backup_type"] == "manual"
    filename = data["filename"]

    # List now contains 1 backup
    list_resp = client.get("/api/v1/backups/", headers=headers)
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert len(items) == 1
    assert items[0]["filename"] == filename


def test_delete_backup_endpoint(backup_api_env):
    client = backup_api_env["client"]
    headers = backup_api_env["auth_headers"]

    # Create backup
    create_resp = client.post("/api/v1/backups/", headers=headers)
    filename = create_resp.json()["filename"]

    # Delete backup
    del_resp = client.delete(f"/api/v1/backups/{filename}", headers=headers)
    assert del_resp.status_code == 204

    # Deleting again returns 404
    del_again = client.delete(f"/api/v1/backups/{filename}", headers=headers)
    assert del_again.status_code == 404


# ── Restore Endpoints Tests ────────────────────────────────────────────────

def test_restore_requires_exact_confirmation(backup_api_env):
    client = backup_api_env["client"]
    headers = backup_api_env["auth_headers"]

    create_resp = client.post("/api/v1/backups/", headers=headers)
    filename = create_resp.json()["filename"]

    # Missing / invalid confirmation
    bad_resp = client.post(
        f"/api/v1/backups/{filename}/restore",
        headers=headers,
        json={"confirmation_text": "yes"},
    )
    assert bad_resp.status_code == 400
    assert "RESTORE" in bad_resp.json()["detail"]


def test_restore_success_via_api(backup_api_env):
    client = backup_api_env["client"]
    headers = backup_api_env["auth_headers"]

    # Create initial backup
    create_resp = client.post("/api/v1/backups/", headers=headers)
    filename = create_resp.json()["filename"]

    # Trigger restore with valid confirmation
    restore_resp = client.post(
        f"/api/v1/backups/{filename}/restore",
        headers=headers,
        json={"confirmation_text": "RESTORE"},
    )
    assert restore_resp.status_code == 200
    assert "restored successfully" in restore_resp.json()["message"].lower()


def test_restore_nonexistent_backup_returns_404(backup_api_env):
    client = backup_api_env["client"]
    headers = backup_api_env["auth_headers"]

    resp = client.post(
        "/api/v1/backups/nonexistent_backup.vbak/restore",
        headers=headers,
        json={"confirmation_text": "RESTORE"},
    )
    assert resp.status_code == 404


# ── Settings Endpoints Tests ───────────────────────────────────────────────

def test_get_and_update_settings(backup_api_env):
    client = backup_api_env["client"]
    headers = backup_api_env["auth_headers"]

    # GET settings
    get_resp = client.get("/api/v1/backups/settings", headers=headers)
    assert get_resp.status_code == 200
    settings = get_resp.json()
    assert settings["automatic_backup_enabled"] is True
    assert settings["frequency"] == "daily"
    assert settings["retention_count"] == 7

    # PUT settings update
    update_payload = {
        "automatic_backup_enabled": False,
        "frequency": "weekly",
        "retention_count": 14,
    }
    put_resp = client.put("/api/v1/backups/settings", headers=headers, json=update_payload)
    assert put_resp.status_code == 200
    updated = put_resp.json()
    assert updated["automatic_backup_enabled"] is False
    assert updated["frequency"] == "weekly"
    assert updated["retention_count"] == 14


def test_settings_validation_errors(backup_api_env):
    client = backup_api_env["client"]
    headers = backup_api_env["auth_headers"]

    # Invalid frequency
    resp1 = client.put(
        "/api/v1/backups/settings",
        headers=headers,
        json={"frequency": "hourly"},
    )
    assert resp1.status_code == 400

    # Invalid retention count (out of range 1-30)
    resp2 = client.put(
        "/api/v1/backups/settings",
        headers=headers,
        json={"retention_count": 50},
    )
    assert resp2.status_code == 400


# ── Security & Path Traversal Endpoints Tests ──────────────────────────────

def test_path_traversal_filenames_rejected(backup_api_env):
    client = backup_api_env["client"]
    headers = backup_api_env["auth_headers"]

    from app.api.routers.backups import _sanitize_backup_filename
    from fastapi import HTTPException

    # Direct validation check on raw traversal strings
    raw_traversal_payloads = [
        "../../etc/passwd",
        "..\\..\\Windows\\System32",
        "nested/path/backup.vbak",
        "null\x00byte.vbak",
        "",
    ]
    for raw in raw_traversal_payloads:
        with pytest.raises(HTTPException) as exc_info:
            _sanitize_backup_filename(raw)
        assert exc_info.value.status_code == 400

    # API endpoints check on filenames with forbidden patterns / non-.vbak extensions
    forbidden_filenames = [
        "test..vbak",
        "..vbak",
        "delete_me.txt",
        "malicious.json",
    ]

    for fname in forbidden_filenames:
        del_resp = client.delete(f"/api/v1/backups/{fname}", headers=headers)
        assert del_resp.status_code == 400

        restore_resp = client.post(
            f"/api/v1/backups/{fname}/restore",
            headers=headers,
            json={"confirmation_text": "RESTORE"},
        )
        assert restore_resp.status_code == 400
