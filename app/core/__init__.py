"""
ZenithX ERP — Core Package

Shared kernel containing constants, enumerations, exceptions, interfaces,
and cross-cutting utilities. This package has ZERO dependencies on UI
frameworks or database layers.
"""

from app.core.constants import AppConstants
from app.core.enums import (
    AuditAction,
    BackupType,
    BusinessType,
    DocumentCategory,
    Environment,
    LicenseType,
    NotificationType,
    ReleaseChannel,
    SyncStatus,
    ThemeMode,
    UserRole,
)
from app.core.exceptions import ZenithXError
from app.core.result import Result

__all__ = [
    "AppConstants",
    "AuditAction",
    "BackupType",
    "BusinessType",
    "DocumentCategory",
    "Environment",
    "LicenseType",
    "NotificationType",
    "ReleaseChannel",
    "Result",
    "SyncStatus",
    "ThemeMode",
    "UserRole",
    "ZenithXError",
]
