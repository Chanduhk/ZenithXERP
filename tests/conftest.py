"""
ZenithX ERP — Pytest Fixtures

Shared fixtures for all test modules: in-memory database, test config,
test repositories, and test services.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

# Ensure project root is on path
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# Force testing environment before any app imports
os.environ["ENVIRONMENT"] = "testing"
os.environ["DB_DRIVER"] = "sqlite"
os.environ["LOG_LEVEL"] = "DEBUG"
os.environ["LOG_FORMAT"] = "text"


from app.config.app_config import AppConfig
from app.config.paths import AppPaths
from app.config.settings import AppSettings
from app.database.base_entity import BaseEntity
from app.database.engine import create_engine_factory
from app.database.session import DatabaseSession

# Ensure all models are registered in BaseEntity.metadata before create_all
import app.models


@pytest.fixture(scope="session", autouse=True)
def test_config():
    """Initialize AppConfig for the entire test session."""
    AppConfig.reset()
    settings = AppSettings(
        ENVIRONMENT="testing",
        DB_DRIVER="sqlite",
        JWT_SECRET="test-secret-key-for-unit-tests-only",
        BCRYPT_ROUNDS=4,  # Fast for testing
        LOG_LEVEL="DEBUG",
        LOG_FORMAT="text",
    )
    paths = AppPaths(environment="testing")
    config = AppConfig.initialize_for_testing(settings=settings, paths=paths)
    yield config
    AppConfig.reset()


@pytest.fixture(scope="function", autouse=True)
def restore_app_config(test_config):
    """Ensure AppConfig is restored to the session default before each test if an integration test wiped it."""
    if AppConfig._instance is None:
        AppConfig._instance = test_config


@pytest.fixture(scope="function")
def db_engine():
    """Create a fresh in-memory SQLite engine for each test."""
    engine = create_engine_factory("sqlite:///:memory:", echo=False)
    BaseEntity.metadata.create_all(bind=engine)
    yield engine
    BaseEntity.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture(scope="function")
def db_session(db_engine):
    """Create a DatabaseSession wrapping the in-memory engine."""
    session = DatabaseSession(db_engine)
    yield session
    session.close_all()


@pytest.fixture(scope="function")
def user_repo(db_session):
    """Create a UserRepository for testing."""
    from app.repositories.user_repository import UserRepository
    return UserRepository(db_session.get_scoped_session())


@pytest.fixture(scope="function")
def role_repo(db_session):
    """Create a RoleRepository for testing."""
    from app.repositories.role_repository import RoleRepository
    return RoleRepository(db_session.get_scoped_session())


@pytest.fixture(scope="function")
def company_repo(db_session):
    """Create a CompanyRepository for testing."""
    from app.repositories.company_repository import CompanyRepository
    return CompanyRepository(db_session.get_scoped_session())


@pytest.fixture(scope="function")
def setting_repo(db_session):
    """Create a SettingRepository for testing."""
    from app.repositories.role_repository import SettingRepository
    return SettingRepository(db_session.get_scoped_session())
