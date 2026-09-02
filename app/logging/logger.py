"""
ZenithX ERP — Logger Factory

Sets up the entire logging subsystem and provides a factory for
creating named loggers with consistent configuration.

Usage:
    # During startup (call once):
    from app.logging.logger import setup_logging
    setup_logging(settings, paths)

    # In any module:
    from app.logging.logger import LoggerFactory
    logger = LoggerFactory.get_logger("app.auth")
    logger.info("User logged in", extra={"user_id": 42})

Context Injection:
    from app.logging.logger import LoggingContext
    LoggingContext.set(user_id=42, company_id=1)
    # All subsequent log calls on this thread include user_id and company_id.
"""

from __future__ import annotations

import logging
import sys
import threading
from pathlib import Path
from typing import Any, Optional

from app.logging.formatters import AuditFormatter, ColoredFormatter, JsonFormatter
from app.logging.handlers import DailyRotatingHandler, ErrorFileHandler, SizedRotatingHandler


class LoggingContext:
    """Thread-local storage for contextual log data.

    When set, the context data (user_id, company_id, session_id) is
    automatically injected into every log record produced on the
    current thread via a custom ``logging.Filter``.
    """

    _local = threading.local()

    @classmethod
    def set(
        cls,
        user_id: Optional[int] = None,
        company_id: Optional[int] = None,
        session_id: Optional[str] = None,
    ) -> None:
        """Set context values for the current thread."""
        cls._local.user_id = user_id
        cls._local.company_id = company_id
        cls._local.session_id = session_id

    @classmethod
    def clear(cls) -> None:
        """Clear all context values for the current thread."""
        cls._local.user_id = None
        cls._local.company_id = None
        cls._local.session_id = None

    @classmethod
    def get(cls, attr: str) -> Any:
        """Get a context value, returning ``None`` if not set."""
        return getattr(cls._local, attr, None)


class _ContextFilter(logging.Filter):
    """Injects ``LoggingContext`` values into every log record.

    Attached to the root logger so all handlers receive context data.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        record.user_id = LoggingContext.get("user_id")  # type: ignore[attr-defined]
        record.company_id = LoggingContext.get("company_id")  # type: ignore[attr-defined]
        record.session_id = LoggingContext.get("session_id")  # type: ignore[attr-defined]
        return True


class LoggerFactory:
    """Creates named loggers with the application-wide configuration.

    All loggers returned by this factory inherit the root logger's
    handlers and filters, ensuring consistent output.
    """

    _initialized: bool = False

    @classmethod
    def get_logger(cls, name: str) -> logging.Logger:
        """Return a named logger.

        Args:
            name: Dot-notation logger name (e.g. ``"app.auth"``).

        Returns:
            A configured ``logging.Logger`` instance.
        """
        return logging.getLogger(name)

    @classmethod
    def is_initialized(cls) -> bool:
        """Return True if the logging system has been set up."""
        return cls._initialized

    @classmethod
    def mark_initialized(cls) -> None:
        """Mark the logging system as initialized."""
        cls._initialized = True


def setup_logging(
    log_level: str = "INFO",
    log_format: str = "text",
    logs_dir: Optional[str | Path] = None,
    log_max_bytes: int = 10 * 1024 * 1024,
    log_backup_count: int = 5,
) -> None:
    """Configure the application-wide logging subsystem.

    This function MUST be called exactly once during application startup,
    before any module writes log output.

    Args:
        log_level: Minimum log level (``"DEBUG"``, ``"INFO"``, etc.).
        log_format: ``"json"`` for structured output or ``"text"`` for colored.
        logs_dir: Directory for log files. If ``None``, only console output.
        log_max_bytes: Maximum size per log file before rotation.
        log_backup_count: Number of rotated log files to keep.
    """
    if LoggerFactory.is_initialized():
        return

    # Resolve numeric level
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)

    # Clear any existing handlers (prevents duplicate output on re-init)
    root_logger.handlers.clear()

    # Add context filter
    root_logger.addFilter(_ContextFilter())

    # ── Console Handler ─────────────────────────────────────────────
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(numeric_level)

    if log_format == "json":
        console_handler.setFormatter(JsonFormatter())
    else:
        # Use colors only when outputting to a real terminal
        use_colors = hasattr(sys.stdout, "isatty") and sys.stdout.isatty()
        console_handler.setFormatter(ColoredFormatter(use_colors=use_colors))

    root_logger.addHandler(console_handler)

    # ── File Handlers (only if logs_dir is provided) ────────────────
    if logs_dir:
        logs_path = Path(logs_dir)
        logs_path.mkdir(parents=True, exist_ok=True)

        # Main application log
        app_handler = SizedRotatingHandler(
            log_path=logs_path / "app.log",
            max_bytes=log_max_bytes,
            backup_count=log_backup_count,
        )
        app_handler.setLevel(numeric_level)
        app_handler.setFormatter(JsonFormatter())
        root_logger.addHandler(app_handler)

        # Error-only log
        error_handler = ErrorFileHandler(
            log_path=logs_path / "error.log",
            max_bytes=log_max_bytes,
            backup_count=log_backup_count,
        )
        error_handler.setFormatter(JsonFormatter())
        root_logger.addHandler(error_handler)

        # Audit log (daily rotation)
        audit_logger = logging.getLogger("app.audit")
        audit_handler = DailyRotatingHandler(
            log_path=logs_path / "audit.log",
            backup_count=90,
        )
        audit_handler.setFormatter(AuditFormatter())
        audit_handler.setLevel(logging.INFO)
        audit_logger.addHandler(audit_handler)
        # Prevent audit logs from propagating to root (avoid duplication)
        # They still go to their own file.

        # Security log (daily rotation)
        security_logger = logging.getLogger("app.security")
        security_handler = DailyRotatingHandler(
            log_path=logs_path / "security.log",
            backup_count=180,
        )
        security_handler.setFormatter(JsonFormatter())
        security_handler.setLevel(logging.INFO)
        security_logger.addHandler(security_handler)

    # Quiet down noisy third-party libraries
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("alembic").setLevel(logging.WARNING)
    logging.getLogger("PIL").setLevel(logging.WARNING)
    logging.getLogger("reportlab").setLevel(logging.WARNING)

    LoggerFactory.mark_initialized()

    # Log successful initialization
    logger = LoggerFactory.get_logger("app.system")
    logger.info(
        "Logging initialized: level=%s, format=%s, dir=%s",
        log_level,
        log_format,
        logs_dir or "console-only",
    )
