"""
ZenithX ERP — Custom Log Handlers

Provides specialized handlers for different log destinations:
    - ``SizedRotatingHandler``: Main app logs with size-based rotation.
    - ``DailyRotatingHandler``: Daily log rotation for audit trails.
    - ``ErrorFileHandler``: Captures only ERROR and CRITICAL to a separate file.
"""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from pathlib import Path


class SizedRotatingHandler(RotatingFileHandler):
    """Rotating file handler that creates parent directories automatically.

    Wraps ``RotatingFileHandler`` with:
        - Auto-creation of the log directory.
        - Sensible defaults for ERP usage.
        - UTF-8 encoding.

    Args:
        log_path: Path to the log file.
        max_bytes: Maximum file size before rotation (default 10 MB).
        backup_count: Number of rotated files to keep (default 5).
    """

    def __init__(
        self,
        log_path: str | Path,
        max_bytes: int = 10 * 1024 * 1024,
        backup_count: int = 5,
    ) -> None:
        path = Path(log_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        super().__init__(
            filename=str(path),
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding="utf-8",
        )


class DailyRotatingHandler(TimedRotatingFileHandler):
    """Timed rotating handler that rotates daily at midnight.

    Used for audit and security logs where daily files are easier to
    archive and review.

    Args:
        log_path: Path to the log file.
        backup_count: Number of daily files to keep (default 90 = ~3 months).
    """

    def __init__(
        self,
        log_path: str | Path,
        backup_count: int = 90,
    ) -> None:
        path = Path(log_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        super().__init__(
            filename=str(path),
            when="midnight",
            interval=1,
            backupCount=backup_count,
            encoding="utf-8",
            utc=True,
        )


class ErrorFileHandler(SizedRotatingHandler):
    """A rotating handler that only captures ERROR and CRITICAL records.

    This provides a quick-access file for operations teams to review
    without sifting through INFO/DEBUG noise.

    Args:
        log_path: Path to the error log file.
        max_bytes: Maximum file size before rotation.
        backup_count: Number of rotated files to keep.
    """

    def __init__(
        self,
        log_path: str | Path,
        max_bytes: int = 10 * 1024 * 1024,
        backup_count: int = 5,
    ) -> None:
        super().__init__(
            log_path=log_path,
            max_bytes=max_bytes,
            backup_count=backup_count,
        )
        self.setLevel(logging.ERROR)
