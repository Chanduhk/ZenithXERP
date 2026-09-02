"""
ZenithX ERP — Enumerations

All enumerations used across the application. Enums enforce type safety and
prevent invalid values from propagating through the system.

Usage:
    from app.core.enums import UserRole, Environment
    if user.role == UserRole.ADMIN: ...
"""

from __future__ import annotations

import enum


class Environment(str, enum.Enum):
    """Application runtime environment."""

    DEVELOPMENT = "development"
    TESTING = "testing"
    PRODUCTION = "production"

    @property
    def is_debug(self) -> bool:
        """Return True if the environment enables debug features."""
        return self in (Environment.DEVELOPMENT, Environment.TESTING)


class UserRole(str, enum.Enum):
    """System-defined user roles for role-based access control."""

    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    MANAGER = "manager"
    ACCOUNTANT = "accountant"
    SALES = "sales"
    SITE_ENGINEER = "site_engineer"
    EMPLOYEE = "employee"

    @property
    def display_name(self) -> str:
        """Human-readable role name."""
        return self.value.replace("_", " ").title()

    @property
    def hierarchy_level(self) -> int:
        """Numeric hierarchy level (lower = more privileges)."""
        _levels = {
            UserRole.SUPER_ADMIN: 0,
            UserRole.ADMIN: 1,
            UserRole.MANAGER: 2,
            UserRole.ACCOUNTANT: 3,
            UserRole.SALES: 3,
            UserRole.SITE_ENGINEER: 3,
            UserRole.EMPLOYEE: 4,
        }
        return _levels[self]

    def has_authority_over(self, other: UserRole) -> bool:
        """Return True if this role outranks *other*."""
        return self.hierarchy_level < other.hierarchy_level


class LicenseType(str, enum.Enum):
    """Software license tiers."""

    TRIAL = "trial"
    FREE = "free"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"
    LIFETIME = "lifetime"

    @property
    def display_name(self) -> str:
        return self.value.title()

    @property
    def is_paid(self) -> bool:
        return self in (
            LicenseType.PROFESSIONAL,
            LicenseType.ENTERPRISE,
            LicenseType.LIFETIME,
        )


class SyncStatus(str, enum.Enum):
    """Record-level synchronization state."""

    PENDING = "pending"
    SYNCED = "synced"
    CONFLICT = "conflict"
    FAILED = "failed"
    LOCAL_ONLY = "local_only"


class NotificationType(str, enum.Enum):
    """In-app notification severity level."""

    SUCCESS = "success"
    WARNING = "warning"
    INFO = "info"
    ERROR = "error"


class BusinessType(str, enum.Enum):
    """Indian business entity classification."""

    PROPRIETORSHIP = "proprietorship"
    PARTNERSHIP = "partnership"
    LLP = "llp"
    PRIVATE_LIMITED = "private_limited"
    PUBLIC_LIMITED = "public_limited"
    ONE_PERSON_COMPANY = "one_person_company"
    HUF = "huf"
    TRUST = "trust"
    SOCIETY = "society"
    COOPERATIVE = "cooperative"
    GOVERNMENT = "government"
    OTHER = "other"

    @property
    def display_name(self) -> str:
        _names = {
            BusinessType.PROPRIETORSHIP: "Proprietorship",
            BusinessType.PARTNERSHIP: "Partnership Firm",
            BusinessType.LLP: "Limited Liability Partnership (LLP)",
            BusinessType.PRIVATE_LIMITED: "Private Limited Company",
            BusinessType.PUBLIC_LIMITED: "Public Limited Company",
            BusinessType.ONE_PERSON_COMPANY: "One Person Company (OPC)",
            BusinessType.HUF: "Hindu Undivided Family (HUF)",
            BusinessType.TRUST: "Trust",
            BusinessType.SOCIETY: "Society",
            BusinessType.COOPERATIVE: "Cooperative Society",
            BusinessType.GOVERNMENT: "Government Body",
            BusinessType.OTHER: "Other",
        }
        return _names.get(self, self.value.replace("_", " ").title())


class AuditAction(str, enum.Enum):
    """Classifies audit log entries."""

    # CRUD
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    RESTORE = "restore"

    # Authentication
    LOGIN = "login"
    LOGOUT = "logout"
    LOGIN_FAILED = "login_failed"
    PASSWORD_CHANGE = "password_change"
    PASSWORD_RESET = "password_reset"
    ACCOUNT_LOCKED = "account_locked"
    ACCOUNT_UNLOCKED = "account_unlocked"

    # Company
    COMPANY_CREATE = "company_create"
    COMPANY_UPDATE = "company_update"
    COMPANY_DELETE = "company_delete"
    COMPANY_SELECT = "company_select"

    # Settings
    SETTING_CHANGE = "setting_change"
    THEME_CHANGE = "theme_change"

    # Backup
    BACKUP_CREATE = "backup_create"
    BACKUP_RESTORE = "backup_restore"

    # License
    LICENSE_ACTIVATE = "license_activate"
    LICENSE_DEACTIVATE = "license_deactivate"
    LICENSE_EXPIRE = "license_expire"

    # System
    SYSTEM_START = "system_start"
    SYSTEM_STOP = "system_stop"
    MIGRATION_RUN = "migration_run"


class ReleaseChannel(str, enum.Enum):
    """Software update release channel."""

    STABLE = "stable"
    BETA = "beta"
    DEVELOPMENT = "development"


class ThemeMode(str, enum.Enum):
    """Application theme mode."""

    LIGHT = "light"
    DARK = "dark"
    AUTO = "auto"

    @property
    def display_name(self) -> str:
        return self.value.title()


class DocumentCategory(str, enum.Enum):
    """Document classification for the document management system."""

    GENERAL = "general"
    INVOICE = "invoice"
    QUOTATION = "quotation"
    PURCHASE_ORDER = "purchase_order"
    RECEIPT = "receipt"
    CONTRACT = "contract"
    DRAWING = "drawing"
    REPORT = "report"
    PHOTO = "photo"
    VIDEO = "video"
    CERTIFICATE = "certificate"
    IDENTITY = "identity"
    BANK = "bank"
    TAX = "tax"
    LEGAL = "legal"
    OTHER = "other"

    @property
    def display_name(self) -> str:
        return self.value.replace("_", " ").title()


class BackupType(str, enum.Enum):
    """Backup classification."""

    FULL = "full"
    INCREMENTAL = "incremental"
    AUTO = "auto"
    MANUAL = "manual"
    PRE_UPDATE = "pre_update"
    PRE_RESTORE = "pre_restore"


class SettingCategory(str, enum.Enum):
    """Groups application settings."""

    GENERAL = "general"
    APPEARANCE = "appearance"
    SECURITY = "security"
    DATABASE = "database"
    BACKUP = "backup"
    SYNC = "sync"
    PRINTING = "printing"
    PDF = "pdf"
    EMAIL = "email"
    NOTIFICATION = "notification"
    LICENSE = "license"
    SYSTEM = "system"


class ActivationMethod(str, enum.Enum):
    """License activation method."""

    ONLINE = "online"
    OFFLINE = "offline"
    LICENSE_KEY = "license_key"
    MACHINE_BINDING = "machine_binding"
    DEVICE_REGISTRATION = "device_registration"


class SyncDirection(str, enum.Enum):
    """Data synchronization direction."""

    UPLOAD = "upload"
    DOWNLOAD = "download"
    BIDIRECTIONAL = "bidirectional"


class JobStatus(str, enum.Enum):
    """Background job execution state."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    RETRYING = "retrying"


class JobPriority(int, enum.Enum):
    """Background job priority (lower value = higher priority)."""

    CRITICAL = 0
    HIGH = 1
    NORMAL = 2
    LOW = 3
    IDLE = 4
