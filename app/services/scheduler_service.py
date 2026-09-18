"""
ZenithX ERP - Background Scheduler Service
"""

import logging
import threading
import time
from datetime import datetime, timedelta
from typing import Optional

from app.core.exceptions import ServiceError
from app.services.backup_service import CompanyBackupService
from app.repositories.role_repository import SettingRepository

logger = logging.getLogger(__name__)


class SchedulerService:
    """Manages application-lifecycle-aware background tasks.
    
    Runs a lightweight thread that periodically checks and executes
    scheduled tasks such as automatic database backups.
    """

    def __init__(
        self,
        backup_service: CompanyBackupService,
        setting_repo: SettingRepository,
    ) -> None:
        self._backup_service = backup_service
        self._setting_repo = setting_repo
        
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        
        # Track last run times
        self._last_backup_time: Optional[datetime] = None

    def start(self) -> None:
        """Start the background scheduler thread."""
        if self._thread is not None and self._thread.is_alive():
            logger.warning("Scheduler thread is already running.")
            return
            
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="ZenithX-Scheduler")
        self._thread.start()
        logger.info("Background scheduler started.")

    def stop(self) -> None:
        """Stop the background scheduler gracefully."""
        if self._thread is None or not self._thread.is_alive():
            return
            
        logger.info("Stopping background scheduler...")
        self._stop_event.set()
        self._thread.join(timeout=5.0)
        logger.info("Background scheduler stopped.")

    def _run_loop(self) -> None:
        """The main loop for the scheduler."""
        while not self._stop_event.is_set():
            try:
                self._tick()
            except Exception as exc:
                logger.exception("Error in background scheduler tick.")
            
            # Sleep for a short interval before checking again
            # Using wait allows for rapid shutdown if _stop_event is set
            self._stop_event.wait(60.0)

    def _tick(self) -> None:
        """Execute all scheduled checks."""
        now = datetime.now()
        
        # 1. Automatic Backup Check
        self._check_automatic_backup(now)

    def _check_automatic_backup(self, now: datetime) -> None:
        # Load settings
        enabled_str = self._setting_repo.get_value("auto_backup_enabled", "true")
        if enabled_str.lower() != "true":
            return
            
        frequency = self._setting_repo.get_value("backup_frequency", "daily")
        retention_str = self._setting_repo.get_value("backup_retention_count", "7")
        try:
            retention_count = int(retention_str)
        except ValueError:
            retention_count = 7
            
        # Determine if backup is due
        # Simple logic: If last backup was more than interval ago, or if we haven't run today
        # We also check the actual backups on disk on first run to populate _last_backup_time
        if self._last_backup_time is None:
            backups = self._backup_service.list_backups()
            auto_backups = [b for b in backups if b.backup_type == "automatic"]
            if auto_backups:
                self._last_backup_time = auto_backups[0].created_at
        
        due = False
        if self._last_backup_time is None:
            due = True
        else:
            if frequency == "daily":
                due = now - self._last_backup_time >= timedelta(days=1)
            elif frequency == "weekly":
                due = now - self._last_backup_time >= timedelta(weeks=1)
            else:
                due = now - self._last_backup_time >= timedelta(days=1)
                
        if due:
            logger.info("Triggering scheduled automatic backup.")
            try:
                self._backup_service.create_backup(backup_type="automatic")
                self._last_backup_time = datetime.now()
                # Run retention cleanup
                self._backup_service.cleanup_old_backups(retention_count)
            except Exception as exc:
                logger.error(f"Automatic backup failed: {exc}")
