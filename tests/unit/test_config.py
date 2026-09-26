"""
ZenithX ERP — Configuration Tests
"""

from __future__ import annotations

import os

import pytest

from app.config.app_config import AppConfig
from app.config.paths import AppPaths
from app.config.settings import AppSettings
from app.core.constants import AppConstants


class TestAppSettings:
    """Tests for the AppSettings dataclass."""

    def test_load_defaults(self):
        """Settings should have sensible defaults when no env vars are set."""
        settings = AppSettings()
        assert settings.APP_NAME == "ZenithX ERP"
        assert settings.ENVIRONMENT == "development"
        assert settings.DB_DRIVER == "sqlite"
        assert settings.BCRYPT_ROUNDS == 12
        assert settings.JWT_ALGORITHM == "HS256"

    def test_frozen_dataclass(self):
        """Settings should be immutable after creation."""
        settings = AppSettings()
        with pytest.raises(AttributeError):
            settings.APP_NAME = "Changed"  # type: ignore[misc]

    def test_is_development(self):
        settings = AppSettings(ENVIRONMENT="development")
        assert settings.is_development is True
        assert settings.is_production is False
        assert settings.is_debug is True

    def test_is_production(self):
        settings = AppSettings(ENVIRONMENT="production")
        assert settings.is_production is True
        assert settings.is_development is False
        assert settings.is_debug is False

    def test_validate_valid_settings(self):
        settings = AppSettings()
        errors = settings.validate()
        assert errors == []

    def test_validate_invalid_environment(self):
        settings = AppSettings(ENVIRONMENT="invalid")
        errors = settings.validate()
        assert any("ENVIRONMENT" in e for e in errors)

    def test_validate_invalid_db_driver(self):
        settings = AppSettings(DB_DRIVER="mysql")
        errors = settings.validate()
        assert any("DB_DRIVER" in e for e in errors)

    def test_validate_invalid_bcrypt_rounds(self):
        settings = AppSettings(BCRYPT_ROUNDS=2)
        errors = settings.validate()
        assert any("BCRYPT_ROUNDS" in e for e in errors)

    def test_validate_invalid_log_level(self):
        settings = AppSettings(LOG_LEVEL="VERBOSE")
        errors = settings.validate()
        assert any("LOG_LEVEL" in e for e in errors)

    def test_log_max_bytes(self):
        settings = AppSettings(LOG_MAX_SIZE_MB=5)
        assert settings.log_max_bytes == 5 * 1024 * 1024

    def test_jwt_secret_auto_generated(self):
        """When JWT_SECRET is empty, load() should auto-generate one."""
        os.environ["JWT_SECRET"] = ""
        settings = AppSettings.load()
        assert settings.JWT_SECRET != ""
        assert settings._jwt_secret_generated is True


class TestAppPaths:
    """Tests for the AppPaths resolver."""

    def test_project_root_inferred(self):
        paths = AppPaths(environment="development")
        assert paths.project_root.exists()

    def test_data_dir_created(self, tmp_path):
        paths = AppPaths(environment="development", project_root=str(tmp_path))
        data_dir = paths.data_dir
        assert data_dir.exists()
        assert data_dir.name == AppConstants.DATA_SUBFOLDER

    def test_logs_dir_created(self, tmp_path):
        paths = AppPaths(environment="development", project_root=str(tmp_path))
        logs_dir = paths.logs_dir
        assert logs_dir.exists()
        assert logs_dir.name == AppConstants.LOGS_SUBFOLDER

    def test_database_file_path(self, tmp_path):
        paths = AppPaths(environment="development", project_root=str(tmp_path))
        db_file = paths.database_file
        assert db_file.name == AppConstants.DB_FILENAME
        assert str(db_file).startswith(str(tmp_path))

    def test_database_url_format(self, tmp_path):
        paths = AppPaths(environment="development", project_root=str(tmp_path))
        url = paths.database_url
        assert url.startswith("sqlite:///")

    def test_db_path_override(self, tmp_path):
        override = tmp_path / "custom" / "my.db"
        paths = AppPaths(
            environment="development",
            project_root=str(tmp_path),
            db_path_override=str(override),
        )
        assert paths.database_file == override

    def test_summary_contains_all_keys(self, tmp_path):
        paths = AppPaths(environment="development", project_root=str(tmp_path))
        summary = paths.summary()
        expected_keys = {
            "project_root", "app_data_root", "data_dir", "database_dir",
            "database_file", "drafts_dir", "logs_dir", "backups_dir",
            "settings_dir", "config_dir", "logos_dir", "exports_dir", "temp_dir",
            "plugins_dir", "documents_dir", "uploads_dir", "assets_dir", "themes_dir",
        }
        assert set(summary.keys()) == expected_keys


class TestAppConfig:
    """Tests for the AppConfig singleton."""

    def test_singleton_pattern(self, test_config):
        config1 = AppConfig.get_instance()
        config2 = AppConfig.get_instance()
        assert config1 is config2

    def test_settings_accessible(self, test_config):
        config = AppConfig.get_instance()
        assert config.settings.ENVIRONMENT == "testing"

    def test_paths_accessible(self, test_config):
        config = AppConfig.get_instance()
        assert config.paths is not None
