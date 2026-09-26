"""
Production Update Hardening Regression Tests.

Verifies:
A. Existing settings keys:
   settings/jwt.key and settings/encryption.key are reused and migrated to config/
B. Existing config keys:
   config/jwt.key and config/encryption.key are used directly
C. Production DB_PATH hardening:
   ENVIRONMENT=production ignores DB_PATH overrides and locks to %APPDATA%/ZenithXERP/database/zenithx.db
D. Existing V1 database:
   Schema migration preserves all legacy records, introduces new tables/columns
E. Fresh installation:
   Missing database is created and fully initialized with all tables
"""

from __future__ import annotations

import os
import sqlite3
import pytest
from pathlib import Path
from unittest.mock import patch
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session

from app.config.app_config import AppConfig
from app.config.paths import AppPaths
from app.config.settings import AppSettings
from app.core.constants import AppConstants
from app.database.sqlite_migrator import SQLiteSchemaMigrator
from app.models.company import Company
from app.models.customer import Customer
from app.models.user import User


class TestKeyPersistenceAndMigration:
    """Test A & B: Persistent key resolution and migration from settings/ to config/."""

    def test_legacy_settings_keys_reused_and_migrated_to_config(self, tmp_path):
        """Test A: Existing keys in settings/ are reused, migrated to config/, and not regenerated."""
        AppConfig.reset()

        # Simulate legacy installation with keys in settings/
        settings_dir = tmp_path / AppConstants.SETTINGS_SUBFOLDER
        settings_dir.mkdir(parents=True, exist_ok=True)
        legacy_jwt = "legacy-secret-jwt-key-xyz-12345"
        legacy_enc = "legacy-fernet-encryption-key-abcde="

        (settings_dir / "jwt.key").write_text(legacy_jwt, encoding="utf-8")
        (settings_dir / "encryption.key").write_text(legacy_enc, encoding="utf-8")

        config_dir = tmp_path / AppConstants.CONFIG_SUBFOLDER
        assert not (config_dir / "jwt.key").exists()
        assert not (config_dir / "encryption.key").exists()

        # Initialize AppConfig pointing to this root
        with patch.dict(os.environ, {"ENVIRONMENT": "development"}):
            config = AppConfig.initialize(project_root=tmp_path)

        # 1. Keys must be reused
        assert config.settings.JWT_SECRET == legacy_jwt
        assert config.settings.ENCRYPTION_KEY == legacy_enc

        # 2. Keys must be migrated to config/
        assert (config_dir / "jwt.key").exists()
        assert (config_dir / "encryption.key").exists()
        assert (config_dir / "jwt.key").read_text(encoding="utf-8").strip() == legacy_jwt
        assert (config_dir / "encryption.key").read_text(encoding="utf-8").strip() == legacy_enc

        AppConfig.reset()

    def test_existing_config_keys_used_directly(self, tmp_path):
        """Test B: Existing keys in config/ are used directly without modification."""
        AppConfig.reset()

        config_dir = tmp_path / AppConstants.CONFIG_SUBFOLDER
        config_dir.mkdir(parents=True, exist_ok=True)
        current_jwt = "current-config-jwt-key-8888"
        current_enc = "current-config-encryption-key-9999="

        (config_dir / "jwt.key").write_text(current_jwt, encoding="utf-8")
        (config_dir / "encryption.key").write_text(current_enc, encoding="utf-8")

        with patch.dict(os.environ, {"ENVIRONMENT": "development"}):
            config = AppConfig.initialize(project_root=tmp_path)

        assert config.settings.JWT_SECRET == current_jwt
        assert config.settings.ENCRYPTION_KEY == current_enc

        AppConfig.reset()


class TestProductionDBPathHardening:
    """Test C: Production DB_PATH cannot be overridden away from %APPDATA%."""

    def test_production_environment_ignores_db_path_override(self, tmp_path):
        """ENVIRONMENT=production ignores DB_PATH and enforces %APPDATA%/ZenithXERP/database/zenithx.db."""
        fake_appdata = tmp_path / "FakeAppData"
        with patch.dict(os.environ, {"APPDATA": str(fake_appdata)}):
            paths = AppPaths(
                environment="production",
                project_root=tmp_path,
                db_path_override=tmp_path / "rogue" / "override.db",
            )
            expected_db = fake_appdata / AppConstants.APP_DATA_FOLDER / AppConstants.DATABASE_SUBFOLDER / AppConstants.DB_FILENAME
            assert paths.database_file == expected_db
            assert paths.database_file != tmp_path / "rogue" / "override.db"

    def test_development_environment_allows_db_path_override(self, tmp_path):
        """ENVIRONMENT=development allows custom DB_PATH for developer workflows."""
        custom_db = tmp_path / "custom" / "dev.db"
        paths = AppPaths(
            environment="development",
            project_root=tmp_path,
            db_path_override=custom_db,
        )
        assert paths.database_file == custom_db

    def test_appconfig_production_db_path_override_ignored(self, tmp_path):
        """AppConfig in production ignores settings.DB_PATH."""
        AppConfig.reset()
        fake_appdata = tmp_path / "FakeAppData"
        with patch.dict(os.environ, {
            "APPDATA": str(fake_appdata),
            "ENVIRONMENT": "production",
            "DB_PATH": str(tmp_path / "ignored.db"),
        }):
            config = AppConfig.initialize(project_root=tmp_path)
            expected_db = fake_appdata / AppConstants.APP_DATA_FOLDER / AppConstants.DATABASE_SUBFOLDER / AppConstants.DB_FILENAME
            assert config.paths.database_file == expected_db

        AppConfig.reset()


class TestDatabaseLifecycle:
    """Test D & E: Existing V1 migration and Fresh Installation."""

    def test_existing_v1_database_preserved_and_migrated(self, tmp_path):
        """Test D: Legacy records survive migration and new schema features function."""
        db_path = tmp_path / "zenithx_v1.db"

        # Create V1 SQLite schema
        with sqlite3.connect(str(db_path)) as conn:
            c = conn.cursor()
            c.execute("""
                CREATE TABLE companies (
                    id VARCHAR(36) PRIMARY KEY,
                    created_at TIMESTAMP,
                    updated_at TIMESTAMP,
                    is_deleted BOOLEAN DEFAULT 0,
                    version INTEGER DEFAULT 1,
                    name VARCHAR(255) NOT NULL,
                    legal_name VARCHAR(255),
                    email VARCHAR(255)
                )
            """)
            c.execute("""
                CREATE TABLE users (
                    id VARCHAR(36) PRIMARY KEY,
                    created_at TIMESTAMP,
                    updated_at TIMESTAMP,
                    is_deleted BOOLEAN DEFAULT 0,
                    version INTEGER DEFAULT 1,
                    username VARCHAR(50) NOT NULL,
                    email VARCHAR(255) NOT NULL,
                    first_name VARCHAR(100) DEFAULT '',
                    last_name VARCHAR(100) DEFAULT ''
                )
            """)
            c.execute("""
                INSERT INTO companies (id, name, legal_name, email)
                VALUES ('comp-100', 'Legacy Enterprises', 'Legacy Enterprises Pvt Ltd', 'admin@legacy.com')
            """)
            c.execute("""
                INSERT INTO users (id, username, email, first_name, last_name)
                VALUES ('user-100', 'legacy_admin', 'admin@legacy.com', 'Legacy', 'Admin')
            """)
            conn.commit()

        # Run migration
        engine = create_engine(f"sqlite:///{db_path}")
        migrator = SQLiteSchemaMigrator(engine)
        migrator.migrate()

        # Verify old data survived
        with Session(engine) as session:
            comp = session.query(Company).filter_by(id="comp-100").first()
            assert comp is not None
            assert comp.name == "Legacy Enterprises"
            assert comp.email == "admin@legacy.com"

            usr = session.query(User).filter_by(id="user-100").first()
            assert usr is not None
            assert usr.username == "legacy_admin"
            assert usr.email == "admin@legacy.com"
            assert usr.first_name == "Legacy"

        # Verify new tables exist
        inspector = inspect(engine)
        table_names = set(inspector.get_table_names())
        assert "invoices" in table_names
        assert "quotations" in table_names
        assert "products" in table_names

        engine.dispose()

    def test_fresh_installation_creates_database_and_all_tables(self, tmp_path):
        """Test E: Fresh install initializes full database schema from empty state."""
        fresh_db_path = tmp_path / "fresh_zenithx.db"
        assert not fresh_db_path.exists()

        engine = create_engine(f"sqlite:///{fresh_db_path}")
        migrator = SQLiteSchemaMigrator(engine)
        migrator.migrate()

        assert fresh_db_path.exists()
        inspector = inspect(engine)
        table_names = set(inspector.get_table_names())

        expected_core_tables = {
            "users", "companies", "roles", "permissions", "customers",
            "vendors", "products", "invoices", "quotations", "payments",
            "app_settings",
        }
        for expected in expected_core_tables:
            assert expected in table_names, f"Table {expected} was not created on fresh installation."

        # Verify new records can be inserted
        with Session(engine) as session:
            new_comp = Company(
                id="fresh-comp-1",
                name="Fresh Install Co",
                legal_name="Fresh Install Company",
            )
            session.add(new_comp)
            session.commit()

        with Session(engine) as session:
            fetched = session.query(Company).filter_by(id="fresh-comp-1").first()
            assert fetched is not None
            assert fetched.name == "Fresh Install Co"

        engine.dispose()
