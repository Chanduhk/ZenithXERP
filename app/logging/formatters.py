"""
ZenithX ERP — Log Formatters

Custom formatters for structured JSON output (production) and
human-readable colored output (development).

Both formatters include: timestamp, level, logger name, message,
and any contextual data injected by ``LoggingContext``.
"""

from __future__ import annotations

import json
import logging
import traceback
from datetime import datetime, timezone
from typing import Any


class JsonFormatter(logging.Formatter):
    """Formats log records as single-line JSON objects.

    Ideal for production environments where logs are ingested by
    centralized logging systems (ELK, Splunk, Cloud Logging).

    Output example::

        {"timestamp":"2025-01-15T10:30:00.123Z","level":"INFO",
         "logger":"app.auth","message":"User logged in",
         "user_id":42,"company_id":1}
    """

    def format(self, record: logging.LogRecord) -> str:
        log_data: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(
                record.created, tz=timezone.utc
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Include module and function for DEBUG level
        if record.levelno <= logging.DEBUG:
            log_data["module"] = record.module
            log_data["function"] = record.funcName
            log_data["line"] = record.lineno

        # Inject context from LoggingContext (stored as extra attributes)
        for attr in ("user_id", "company_id", "session_id", "request_id"):
            value = getattr(record, attr, None)
            if value is not None:
                log_data[attr] = value

        # Include any extra data passed via the `extra` dict
        extra_data = getattr(record, "extra_data", None)
        if extra_data and isinstance(extra_data, dict):
            log_data["data"] = extra_data

        # Exception info
        if record.exc_info and record.exc_info[1] is not None:
            log_data["exception"] = {
                "type": record.exc_info[0].__name__ if record.exc_info[0] else "Unknown",
                "message": str(record.exc_info[1]),
                "traceback": traceback.format_exception(*record.exc_info),
            }

        return json.dumps(log_data, ensure_ascii=False, default=str)


class ColoredFormatter(logging.Formatter):
    """Formats log records with ANSI colors for terminal readability.

    Used in development mode. Colors are:
        - DEBUG:    Cyan
        - INFO:     Green
        - WARNING:  Yellow
        - ERROR:    Red
        - CRITICAL: Red + Bold

    Output example::

        2025-01-15 10:30:00 | INFO     | app.auth        | User logged in
    """

    # ANSI color codes
    COLORS = {
        "DEBUG": "\033[36m",      # Cyan
        "INFO": "\033[32m",       # Green
        "WARNING": "\033[33m",    # Yellow
        "ERROR": "\033[31m",      # Red
        "CRITICAL": "\033[1;31m", # Bold Red
    }
    RESET = "\033[0m"
    DIM = "\033[2m"

    def __init__(self, use_colors: bool = True) -> None:
        super().__init__()
        self.use_colors = use_colors

    def format(self, record: logging.LogRecord) -> str:
        timestamp = datetime.fromtimestamp(record.created).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        level = record.levelname.ljust(8)
        logger_name = record.name.ljust(20)
        message = record.getMessage()

        if self.use_colors:
            color = self.COLORS.get(record.levelname, "")
            line = (
                f"{self.DIM}{timestamp}{self.RESET} | "
                f"{color}{level}{self.RESET} | "
                f"{self.DIM}{logger_name}{self.RESET} | "
                f"{message}"
            )
        else:
            line = f"{timestamp} | {level} | {logger_name} | {message}"

        # Append context info if available
        context_parts: list[str] = []
        for attr in ("user_id", "company_id", "session_id"):
            value = getattr(record, attr, None)
            if value is not None:
                context_parts.append(f"{attr}={value}")
        if context_parts:
            context_str = " | ".join(context_parts)
            if self.use_colors:
                line += f" {self.DIM}[{context_str}]{self.RESET}"
            else:
                line += f" [{context_str}]"

        # Exception
        if record.exc_info and record.exc_info[1] is not None:
            exc_text = "".join(traceback.format_exception(*record.exc_info))
            if self.use_colors:
                line += f"\n{self.COLORS['ERROR']}{exc_text}{self.RESET}"
            else:
                line += f"\n{exc_text}"

        return line


class AuditFormatter(logging.Formatter):
    """Formats audit-specific log records with action, entity, and user details.

    Output is structured but human-readable, suitable for compliance review.

    Output example::

        2025-01-15T10:30:00Z | AUDIT | user_id=42 | company_id=1 |
        action=CREATE | entity=Invoice#123 | User created invoice
    """

    def format(self, record: logging.LogRecord) -> str:
        timestamp = datetime.fromtimestamp(
            record.created, tz=timezone.utc
        ).isoformat()

        parts = [timestamp, "AUDIT"]

        for attr in ("user_id", "company_id", "action", "entity_type", "entity_id"):
            value = getattr(record, attr, None)
            if value is not None:
                parts.append(f"{attr}={value}")

        parts.append(record.getMessage())

        return " | ".join(parts)
