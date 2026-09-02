"""
ZenithX ERP - Database backup and restore service.
"""

from __future__ import annotations

import logging
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from app.config.app_config import AppConfig
from app.core.exceptions import ServiceError

logger = logging.getLogger(__name__)


class CompanyBackupService:
    """Creates and restores safe SQLite database backups."""

    def __init__(self) -> None:
        paths = AppConfig.get_instance().paths
        self._database_path = paths.database_file
        self._backup_dir = paths.backups_dir

    def create_backup(self, company_id: str = "", destination_path: str | None = None) -> Path:
        """Create a consistent backup of the current SQLite database."""
        if not self._database_path.exists():
            raise ServiceError("The database file does not exist yet. Create a company before backing up.")

        destination = Path(destination_path) if destination_path else self._default_backup_path(company_id)
        destination.parent.mkdir(parents=True, exist_ok=True)

        try:
            with sqlite3.connect(str(self._database_path)) as source:
                with sqlite3.connect(str(destination)) as target:
                    source.backup(target)
            logger.info("Database backup created at %s.", destination)
            return destination
        except sqlite3.DatabaseError as exc:
            logger.exception("Database backup failed.")
            raise ServiceError("Database backup failed. Check the application log for details.") from exc

    def restore_backup(self, company_id: str = "", source_path: str | None = None) -> Path:
        """Restore the database from a backup after preserving the current file."""
        if not source_path:
            raise ServiceError("Select a backup file to restore.")

        source = Path(source_path)
        if not source.exists():
            raise ServiceError(f"Backup file was not found: {source}")

        try:
            if self._database_path.exists():
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                pre_restore = self._backup_dir / f"pre_restore_{company_id or 'database'}_{timestamp}.db"
                pre_restore.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(self._database_path, pre_restore)

            with sqlite3.connect(str(source)) as conn:
                result = conn.execute("PRAGMA quick_check").fetchone()
            if not result or result[0] != "ok":
                raise sqlite3.DatabaseError(f"Backup quick_check returned {result!r}")

            self._database_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, self._database_path)
            logger.info("Database restored from %s.", source)
            return self._database_path
        except sqlite3.DatabaseError as exc:
            logger.exception("Database restore failed.")
            raise ServiceError("Database restore failed because the selected backup is not valid.") from exc
        except OSError as exc:
            logger.exception("Database restore failed due to a file system error.")
            raise ServiceError("Database restore failed. Check folder permissions and try again.") from exc

    def _default_backup_path(self, company_id: str) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        label = company_id or "database"
        return self._backup_dir / f"backup_{label}_{timestamp}.db"
