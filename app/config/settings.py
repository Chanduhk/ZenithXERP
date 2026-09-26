"""
ZenithX ERP — Application Settings

A frozen dataclass that holds every configurable parameter. Values are
loaded from environment variables (via ``python-dotenv``) with sensible
defaults. The dataclass is frozen after construction to prevent accidental
mutation at runtime.

Loading Order:
    1. Hardcoded defaults in the dataclass.
    2. ``.env`` file in the project root (if present).
    3. Actual OS environment variables (highest priority).

Usage:
    from app.config.settings import AppSettings

    settings = AppSettings.load()
    print(settings.APP_NAME)
    print(settings.JWT_EXPIRY_MINUTES)
"""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv


def _env(key: str, default: str = "") -> str:
    """Read an environment variable, returning *default* if unset or empty."""
    return os.environ.get(key, default) or default


def _env_bool(key: str, default: bool = False) -> bool:
    """Read an environment variable as a boolean."""
    value = _env(key, str(default)).lower()
    return value in ("true", "1", "yes", "on")


def _env_int(key: str, default: int = 0) -> int:
    """Read an environment variable as an integer."""
    value = _env(key, str(default))
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


@dataclass(frozen=True)
class AppSettings:
    """Immutable application settings populated from the environment.

    Once created via ``AppSettings.load()``, no attribute can be changed.
    To alter settings, modify the ``.env`` file and restart the application.
    """

    # ── Application ─────────────────────────────────────────────────────
    APP_NAME: str = "ZenithX ERP"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"

    # ── Database ────────────────────────────────────────────────────────
    DB_DRIVER: str = "sqlite"
    DB_PATH: str = ""
    DB_ECHO: bool = False

    # Future PostgreSQL
    PG_HOST: str = "localhost"
    PG_PORT: int = 5432
    PG_DATABASE: str = "zenithx_erp"
    PG_USER: str = ""
    PG_PASSWORD: str = ""

    # ── Security ────────────────────────────────────────────────────────
    JWT_SECRET: str = ""
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRY_MINUTES: int = 60
    BCRYPT_ROUNDS: int = 12
    SESSION_TIMEOUT_MINUTES: int = 30

    # ── Logging ─────────────────────────────────────────────────────────
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "text"
    LOG_MAX_SIZE_MB: int = 10
    LOG_BACKUP_COUNT: int = 5

    # ── Features ────────────────────────────────────────────────────────
    AUTO_BACKUP_ENABLED: bool = True
    AUTO_BACKUP_INTERVAL_HOURS: int = 24
    SYNC_ENABLED: bool = False
    PLUGIN_DIR: str = ""
    FRONTEND_BASE_URL: str = "http://localhost:5173"

    # ── Derived (not from env) ──────────────────────────────────────────
    _jwt_secret_generated: bool = field(default=False, repr=False, compare=False)

    # ── Encryption ──────────────────────────────────────────────────────
    ENCRYPTION_KEY: str = ""
    _encryption_key_generated: bool = field(default=False, repr=False, compare=False)

    # ── Factory ─────────────────────────────────────────────────────────

    @classmethod
    def load(cls, env_file: Optional[str | Path] = None) -> AppSettings:
        """Create settings by reading the environment.

        Args:
            env_file: Path to a ``.env`` file. If ``None``, searches the
                current working directory and parent directories.

        Returns:
            A frozen ``AppSettings`` instance.
        """
        # Load .env file into os.environ
        if env_file:
            load_dotenv(dotenv_path=str(env_file), override=False)
        else:
            load_dotenv(override=False)

        # Resolve JWT secret
        jwt_secret = _env("JWT_SECRET")
        jwt_generated = False
        if not jwt_secret:
            jwt_secret = secrets.token_urlsafe(64)
            jwt_generated = True

        # Resolve Encryption Key
        encryption_key = _env("ENCRYPTION_KEY")
        encryption_key_generated = False
        if not encryption_key:
            from cryptography.fernet import Fernet
            encryption_key = Fernet.generate_key().decode()
            encryption_key_generated = True

        return cls(
            # Application
            APP_NAME=_env("APP_NAME", "ZenithX ERP"),
            APP_VERSION=_env("APP_VERSION", "1.0.0"),
            ENVIRONMENT=_env("ENVIRONMENT", "development"),
            # Database
            DB_DRIVER=_env("DB_DRIVER", "sqlite"),
            DB_PATH=_env("DB_PATH", ""),
            DB_ECHO=_env_bool("DB_ECHO", False),
            # Future PostgreSQL
            PG_HOST=_env("PG_HOST", "localhost"),
            PG_PORT=_env_int("PG_PORT", 5432),
            PG_DATABASE=_env("PG_DATABASE", "zenithx_erp"),
            PG_USER=_env("PG_USER", ""),
            PG_PASSWORD=_env("PG_PASSWORD", ""),
            # Security
            JWT_SECRET=jwt_secret,
            JWT_ALGORITHM=_env("JWT_ALGORITHM", "HS256"),
            JWT_EXPIRY_MINUTES=_env_int("JWT_EXPIRY_MINUTES", 60),
            BCRYPT_ROUNDS=_env_int("BCRYPT_ROUNDS", 12),
            SESSION_TIMEOUT_MINUTES=_env_int("SESSION_TIMEOUT_MINUTES", 30),
            # Logging
            LOG_LEVEL=_env("LOG_LEVEL", "INFO"),
            LOG_FORMAT=_env("LOG_FORMAT", "text"),
            LOG_MAX_SIZE_MB=_env_int("LOG_MAX_SIZE_MB", 10),
            LOG_BACKUP_COUNT=_env_int("LOG_BACKUP_COUNT", 5),
            # Features
            AUTO_BACKUP_ENABLED=_env_bool("AUTO_BACKUP_ENABLED", True),
            AUTO_BACKUP_INTERVAL_HOURS=_env_int("AUTO_BACKUP_INTERVAL_HOURS", 24),
            SYNC_ENABLED=_env_bool("SYNC_ENABLED", False),
            PLUGIN_DIR=_env("PLUGIN_DIR", ""),
            FRONTEND_BASE_URL=_env("FRONTEND_BASE_URL", "http://localhost:5173"),
            # Internal
            _jwt_secret_generated=jwt_generated,
            ENCRYPTION_KEY=encryption_key,
            _encryption_key_generated=encryption_key_generated,
        )

    # ── Convenience Properties ──────────────────────────────────────────

    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT == "development"

    @property
    def is_testing(self) -> bool:
        return self.ENVIRONMENT == "testing"

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"

    @property
    def is_debug(self) -> bool:
        return self.ENVIRONMENT in ("development", "testing")

    @property
    def log_max_bytes(self) -> int:
        """Log file max size in bytes."""
        return self.LOG_MAX_SIZE_MB * 1024 * 1024

    # ── Validation ──────────────────────────────────────────────────────

    def validate(self) -> list[str]:
        """Return a list of validation error messages (empty = valid)."""
        errors: list[str] = []

        if self.ENVIRONMENT not in ("development", "testing", "production"):
            errors.append(
                f"Invalid ENVIRONMENT '{self.ENVIRONMENT}'. "
                f"Must be development, testing, or production."
            )

        if self.DB_DRIVER not in ("sqlite", "postgresql"):
            errors.append(
                f"Invalid DB_DRIVER '{self.DB_DRIVER}'. Must be sqlite or postgresql."
            )

        if self.DB_DRIVER == "postgresql":
            if not self.PG_HOST:
                errors.append("PG_HOST is required when DB_DRIVER=postgresql.")
            if not self.PG_USER:
                errors.append("PG_USER is required when DB_DRIVER=postgresql.")

        if self.BCRYPT_ROUNDS < 4 or self.BCRYPT_ROUNDS > 31:
            errors.append(
                f"BCRYPT_ROUNDS must be between 4 and 31, got {self.BCRYPT_ROUNDS}."
            )

        if self.JWT_EXPIRY_MINUTES < 1:
            errors.append("JWT_EXPIRY_MINUTES must be at least 1.")

        if self.LOG_LEVEL not in ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"):
            errors.append(f"Invalid LOG_LEVEL '{self.LOG_LEVEL}'.")

        if self.LOG_FORMAT not in ("json", "text"):
            errors.append(f"Invalid LOG_FORMAT '{self.LOG_FORMAT}'. Must be json or text.")

        return errors
