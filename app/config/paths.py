"""
ZenithX ERP — Centralized Path Resolver

Every filesystem path the application uses MUST be obtained through this
module. Direct path construction elsewhere in the codebase is forbidden.

In **production** mode, application data lives under::

    %APPDATA%\\ZenithXERP\\

In **development** mode, data lives relative to the project root::

    ./data/
    ./logs/

Usage:
    from app.config.paths import AppPaths

    paths = AppPaths(environment="development", project_root="C:/project")
    db_path = paths.database_file
    log_dir = paths.logs_dir
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Optional

from app.core.constants import AppConstants


class AppPaths:
    """Resolves and lazily creates all application directories.

    All directory properties create the directory on first access if it
    does not already exist (``mkdir(parents=True, exist_ok=True)``).

    Attributes:
        environment: ``"development"``, ``"testing"``, or ``"production"``.
        project_root: The project source root (used in dev/test mode).
    """

    def __init__(
        self,
        environment: str = "development",
        project_root: Optional[str | Path] = None,
        db_path_override: Optional[str | Path] = None,
    ) -> None:
        self.environment = environment
        self._db_path_override = Path(db_path_override) if db_path_override else None

        if project_root:
            self._project_root = Path(project_root).resolve()
        else:
            # Infer project root from the location of this file:
            # app/config/paths.py → project root is 3 levels up.
            self._project_root = Path(__file__).resolve().parent.parent.parent

    # ── Root Directories ────────────────────────────────────────────────

    @property
    def project_root(self) -> Path:
        """The project source root directory."""
        return self._project_root

    @property
    def app_data_root(self) -> Path:
        """Top-level application data directory.

        - Production: ``%APPDATA%\\ZenithXERP``
        - Dev/Test: ``<project_root>``
        """
        if self.environment == "production" or getattr(sys, "frozen", False):
            appdata = os.environ.get("APPDATA", "")
            if not appdata:
                # Fallback for non-Windows or missing APPDATA
                appdata = str(Path.home() / "AppData" / "Roaming")
            root = Path(appdata) / AppConstants.APP_DATA_FOLDER
        else:
            root = self._project_root

        root.mkdir(parents=True, exist_ok=True)
        return root

    # ── Data ────────────────────────────────────────────────────────────

    @property
    def data_dir(self) -> Path:
        """Directory for database files and persistent data."""
        d = self.app_data_root / AppConstants.DATA_SUBFOLDER
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def database_dir(self) -> Path:
        """Directory for SQLite database files."""
        d = self.app_data_root / AppConstants.DATABASE_SUBFOLDER
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def drafts_dir(self) -> Path:
        d = self.app_data_root / AppConstants.DRAFTS_SUBFOLDER
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def config_dir(self) -> Path:
        """Directory for persistent configuration files and keys."""
        d = self.app_data_root / AppConstants.CONFIG_SUBFOLDER
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def settings_dir(self) -> Path:
        d = self.app_data_root / AppConstants.SETTINGS_SUBFOLDER
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def logos_dir(self) -> Path:
        d = self.app_data_root / AppConstants.LOGOS_SUBFOLDER
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def exports_dir(self) -> Path:
        d = self.app_data_root / AppConstants.EXPORTS_SUBFOLDER
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def database_file(self) -> Path:
        """Full path to the SQLite database file."""
        is_production = self.environment == "production" or getattr(sys, "frozen", False)
        if self._db_path_override and not is_production:
            self._db_path_override.parent.mkdir(parents=True, exist_ok=True)
            return self._db_path_override
        return self.database_dir / AppConstants.DB_FILENAME

    @property
    def database_url(self) -> str:
        """SQLAlchemy connection URL for the configured database."""
        return f"sqlite:///{self.database_file}"

    # ── Logs ────────────────────────────────────────────────────────────

    @property
    def logs_dir(self) -> Path:
        """Directory for log files."""
        d = self.app_data_root / AppConstants.LOGS_SUBFOLDER
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def app_log_file(self) -> Path:
        """Path to the main application log file."""
        return self.logs_dir / "app.log"

    @property
    def error_log_file(self) -> Path:
        """Path to the error-only log file."""
        return self.logs_dir / "error.log"

    @property
    def audit_log_file(self) -> Path:
        """Path to the audit trail log file."""
        return self.logs_dir / "audit.log"

    @property
    def security_log_file(self) -> Path:
        """Path to the security events log file."""
        return self.logs_dir / "security.log"

    # ── Backups ─────────────────────────────────────────────────────────

    @property
    def backups_dir(self) -> Path:
        """Directory for database backups."""
        d = self.app_data_root / AppConstants.BACKUPS_SUBFOLDER
        d.mkdir(parents=True, exist_ok=True)
        return d

    # ── Temp ────────────────────────────────────────────────────────────

    @property
    def temp_dir(self) -> Path:
        """Directory for temporary files (cleared on startup)."""
        d = self.app_data_root / AppConstants.TEMP_SUBFOLDER
        d.mkdir(parents=True, exist_ok=True)
        return d

    # ── Plugins ─────────────────────────────────────────────────────────

    @property
    def plugins_dir(self) -> Path:
        """Directory for plugin modules."""
        d = self.app_data_root / AppConstants.PLUGINS_SUBFOLDER
        d.mkdir(parents=True, exist_ok=True)
        return d

    # ── Documents ───────────────────────────────────────────────────────

    @property
    def documents_dir(self) -> Path:
        """Directory for uploaded / attached documents."""
        d = self.app_data_root / AppConstants.DOCUMENTS_SUBFOLDER
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def uploads_dir(self) -> Path:
        """Directory for general file uploads."""
        d = self.app_data_root / AppConstants.UPLOADS_SUBFOLDER
        d.mkdir(parents=True, exist_ok=True)
        return d

    # ── Cache ───────────────────────────────────────────────────────────

    @property
    def cache_dir(self) -> Path:
        """Directory for cached data."""
        d = self.app_data_root / AppConstants.CACHE_SUBFOLDER
        d.mkdir(parents=True, exist_ok=True)
        return d

    # ── Assets (read-only, bundled with the application) ────────────────

    @property
    def assets_dir(self) -> Path:
        """Directory for static assets (icons, images, fonts)."""
        if getattr(sys, "frozen", False):
            # Running as a PyInstaller bundle
            base = Path(sys._MEIPASS)  # type: ignore[attr-defined]
        else:
            base = self._project_root
        return base / "assets"

    @property
    def icons_dir(self) -> Path:
        return self.assets_dir / "icons"

    @property
    def images_dir(self) -> Path:
        return self.assets_dir / "images"

    @property
    def fonts_dir(self) -> Path:
        return self.assets_dir / "fonts"

    # ── Resources (templates, etc.) ─────────────────────────────────────

    @property
    def resources_dir(self) -> Path:
        if getattr(sys, "frozen", False):
            base = Path(sys._MEIPASS)  # type: ignore[attr-defined]
        else:
            base = self._project_root
        return base / "resources"

    @property
    def templates_dir(self) -> Path:
        return self.resources_dir / "templates"

    # ── Themes ──────────────────────────────────────────────────────────

    @property
    def themes_dir(self) -> Path:
        if getattr(sys, "frozen", False):
            base = Path(sys._MEIPASS)  # type: ignore[attr-defined]
        else:
            base = self._project_root
        return base / "app" / "themes"

    # ── Alembic ─────────────────────────────────────────────────────────

    @property
    def alembic_dir(self) -> Path:
        """Directory containing Alembic migration configuration."""
        return self._project_root / "app" / "database" / "migrations"

    @property
    def alembic_ini(self) -> Path:
        """Path to the alembic.ini file."""
        return self._project_root / "app" / "database" / "alembic.ini"

    # ── Summary ─────────────────────────────────────────────────────────

    def summary(self) -> dict[str, str]:
        """Return a dict of all resolved paths (for logging on startup)."""
        return {
            "project_root": str(self.project_root),
            "app_data_root": str(self.app_data_root),
            "data_dir": str(self.data_dir),
            "database_dir": str(self.database_dir),
            "database_file": str(self.database_file),
            "drafts_dir": str(self.drafts_dir),
            "logs_dir": str(self.logs_dir),
            "backups_dir": str(self.backups_dir),
            "config_dir": str(self.config_dir),
            "settings_dir": str(self.settings_dir),
            "logos_dir": str(self.logos_dir),
            "exports_dir": str(self.exports_dir),
            "temp_dir": str(self.temp_dir),
            "plugins_dir": str(self.plugins_dir),
            "documents_dir": str(self.documents_dir),
            "uploads_dir": str(self.uploads_dir),
            "assets_dir": str(self.assets_dir),
            "themes_dir": str(self.themes_dir),
        }
