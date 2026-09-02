"""
ZenithX ERP — Date & Time Utilities
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from app.core.constants import AppConstants


def utc_now() -> datetime:
    """Return the current UTC time as a timezone-aware datetime."""
    return datetime.now(timezone.utc)


def format_date(dt: Optional[datetime], fmt: Optional[str] = None) -> str:
    """Format a datetime for display.

    Args:
        dt: The datetime to format. Returns ``"—"`` if ``None``.
        fmt: strftime format string. Defaults to ``AppConstants.DEFAULT_DATE_FORMAT``.
    """
    if dt is None:
        return "—"
    return dt.strftime(fmt or AppConstants.DEFAULT_DATE_FORMAT)


def format_datetime(dt: Optional[datetime], fmt: Optional[str] = None) -> str:
    """Format a datetime with time for display."""
    if dt is None:
        return "—"
    return dt.strftime(fmt or AppConstants.DEFAULT_DATETIME_FORMAT)


def get_financial_year(dt: Optional[datetime] = None) -> str:
    """Return the financial year string (e.g. ``"2025-26"``) for a date.

    Uses Indian financial year starting April (configurable via constants).
    """
    dt = dt or utc_now()
    start_month = AppConstants.FINANCIAL_YEAR_START_MONTH
    if dt.month >= start_month:
        return f"{dt.year}-{str(dt.year + 1)[-2:]}"
    return f"{dt.year - 1}-{str(dt.year)[-2:]}"


def time_ago(dt: datetime) -> str:
    """Return a human-readable relative time string (e.g. ``"5 minutes ago"``)."""
    now = utc_now()
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    diff = now - dt
    seconds = int(diff.total_seconds())

    if seconds < 0:
        return "just now"
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        minutes = seconds // 60
        return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
    if seconds < 86400:
        hours = seconds // 3600
        return f"{hours} hour{'s' if hours != 1 else ''} ago"
    if seconds < 604800:
        days = seconds // 86400
        return f"{days} day{'s' if days != 1 else ''} ago"
    if seconds < 2592000:
        weeks = seconds // 604800
        return f"{weeks} week{'s' if weeks != 1 else ''} ago"
    return format_date(dt)
