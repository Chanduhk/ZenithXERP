"""
ZenithX ERP — Application Configuration Loader

Singleton that orchestrates settings loading, path resolution, and
startup validation. All other modules obtain their configuration through
this object.

Usage:
    from app.config.app_config import AppConfig

    # First call initializes; subsequent calls return the same instance.
    config = AppConfig.get_instance()

    print(config.settings.APP_NAME)
    print(config.paths.database_file)
"""

from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Optional

from app.config.paths import AppPaths
from app.config.settings import AppSettings
from app.core.exceptions import ConfigurationError

logger = logging.getLogger("app.config")


class AppConfig:
    """Centralized configuration singleton.

    Holds the loaded ``AppSettings`` and ``AppPaths`` instances and
    provides validation on startup.

    Thread-safe: uses double-checked locking for the singleton.
    """

    _instance: Optional[AppConfig] = None
    _lock = threading.Lock()

    def __init__(
        self,
        settings: AppSettings,
        paths: AppPaths,
    ) -> None:
        self._settings = settings
        self._paths = paths

    # ── Singleton Access ────────────────────────────────────────────────

    @classmethod
    def get_instance(cls) -> AppConfig:
        """Return the singleton ``AppConfig`` instance.

        Raises:
            ConfigurationError: If ``initialize()`` has not been called.
        """
        if cls._instance is None:
            raise ConfigurationError(
                "AppConfig has not been initialized. "
                "Call AppConfig.initialize() during application startup.",
                details={"setting_name": "AppConfig"},
            )
        return cls._instance

    @classmethod
    def initialize(
        cls,
        env_file: Optional[str | Path] = None,
        project_root: Optional[str | Path] = None,
    ) -> AppConfig:
        """Load settings, resolve paths, validate, and store the singleton.

        This MUST be called once during application startup, before any
        other module accesses ``AppConfig.get_instance()``.

        Args:
            env_file: Path to a ``.env`` file (optional).
            project_root: Override for the project root directory.

        Returns:
            The initialized ``AppConfig`` singleton.

        Raises:
            ConfigurationError: If settings validation fails.
        """
        with cls._lock:
            if cls._instance is not None:
                logger.warning("AppConfig.initialize() called more than once; returning existing.")
                return cls._instance

            # Load settings
            settings = AppSettings.load(env_file=env_file)

            # Validate
            errors = settings.validate()
            if errors:
                error_msg = "Configuration validation failed:\n" + "\n".join(
                    f"  - {e}" for e in errors
                )
                raise ConfigurationError(error_msg)

            # Resolve paths - ignore DB_PATH in production to enforce %APPDATA%
            import sys
            is_production = settings.ENVIRONMENT == "production" or getattr(sys, "frozen", False)
            db_override = Path(settings.DB_PATH) if settings.DB_PATH and not is_production else None
            paths = AppPaths(
                environment=settings.ENVIRONMENT,
                project_root=project_root,
                db_path_override=db_override,
            )

            if settings._jwt_secret_generated:
                # To ensure login sessions persist across app restarts, we must persist
                # the auto-generated JWT secret to a stable file under %APPDATA%\ZenithXERP\config\.
                jwt_config_file = paths.config_dir / "jwt.key"
                jwt_legacy_file = paths.settings_dir / "jwt.key"

                saved_secret = None
                if jwt_config_file.exists():
                    val = jwt_config_file.read_text(encoding="utf-8").strip()
                    if val:
                        saved_secret = val
                elif jwt_legacy_file.exists():
                    val = jwt_legacy_file.read_text(encoding="utf-8").strip()
                    if val:
                        saved_secret = val
                        # Migrate legacy key to config_dir safely
                        try:
                            paths.config_dir.mkdir(parents=True, exist_ok=True)
                            jwt_config_file.write_text(val, encoding="utf-8")
                            logger.info("Migrated legacy JWT key from settings/ to config/")
                        except Exception as e:
                            logger.warning("Could not copy legacy JWT key to config/: %s", e)

                if saved_secret:
                    import dataclasses
                    settings = dataclasses.replace(settings, JWT_SECRET=saved_secret, _jwt_secret_generated=False)
                else:
                    paths.config_dir.mkdir(parents=True, exist_ok=True)
                    jwt_config_file.write_text(settings.JWT_SECRET, encoding="utf-8")

            if settings._encryption_key_generated:
                # Same for the integration encryption key under %APPDATA%\ZenithXERP\config\.
                enc_config_file = paths.config_dir / "encryption.key"
                enc_legacy_file = paths.settings_dir / "encryption.key"

                saved_enc = None
                if enc_config_file.exists():
                    val = enc_config_file.read_text(encoding="utf-8").strip()
                    if val:
                        saved_enc = val
                elif enc_legacy_file.exists():
                    val = enc_legacy_file.read_text(encoding="utf-8").strip()
                    if val:
                        saved_enc = val
                        # Migrate legacy key to config_dir safely
                        try:
                            paths.config_dir.mkdir(parents=True, exist_ok=True)
                            enc_config_file.write_text(val, encoding="utf-8")
                            logger.info("Migrated legacy encryption key from settings/ to config/")
                        except Exception as e:
                            logger.warning("Could not copy legacy encryption key to config/: %s", e)

                if saved_enc:
                    import dataclasses
                    settings = dataclasses.replace(settings, ENCRYPTION_KEY=saved_enc, _encryption_key_generated=False)
                else:
                    paths.config_dir.mkdir(parents=True, exist_ok=True)
                    enc_config_file.write_text(settings.ENCRYPTION_KEY, encoding="utf-8")

            instance = cls(settings=settings, paths=paths)
            cls._instance = instance

            # Log startup configuration
            logger.info(
                "Configuration loaded: environment=%s, db_driver=%s",
                settings.ENVIRONMENT,
                settings.DB_DRIVER,
            )
            if settings._jwt_secret_generated:
                logger.debug("JWT_SECRET auto-generated and persisted to %s", paths.config_dir / "jwt.key")

            for path_name, path_value in paths.summary().items():
                logger.debug("  %s = %s", path_name, path_value)

            return instance

    # ── Properties ──────────────────────────────────────────────────────

    @property
    def settings(self) -> AppSettings:
        """The loaded application settings."""
        return self._settings

    @property
    def paths(self) -> AppPaths:
        """The resolved application paths."""
        return self._paths

    # ── Testing Support ─────────────────────────────────────────────────

    @classmethod
    def reset(cls) -> None:
        """Reset the singleton (for testing only).

        This method is intentionally NOT thread-safe because it should
        only be used in test teardown.
        """
        cls._instance = None

    @classmethod
    def initialize_for_testing(
        cls,
        settings: Optional[AppSettings] = None,
        paths: Optional[AppPaths] = None,
    ) -> AppConfig:
        """Create a test configuration without reading .env files.

        Args:
            settings: Override settings (defaults used if ``None``).
            paths: Override paths (defaults used if ``None``).

        Returns:
            A fresh ``AppConfig`` instance (also stored as the singleton).
        """
        cls.reset()
        test_settings = settings or AppSettings(ENVIRONMENT="testing")
        test_paths = paths or AppPaths(environment="testing")

        instance = cls(settings=test_settings, paths=test_paths)
        cls._instance = instance
        return instance
