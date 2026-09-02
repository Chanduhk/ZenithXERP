"""
ZenithX ERP — Abstract Interfaces (Protocols)

Defines the contracts that service and repository implementations must
fulfill. Using ``Protocol`` (structural subtyping) over ``ABC`` so that
implementations do not need to explicitly inherit — they just need to
satisfy the shape.

These interfaces enforce the Clean Architecture boundary: higher layers
depend on interfaces, not on concrete implementations.

Usage:
    from app.core.interfaces import IRepository, IAuthService

    class UserRepository(IRepository[User]):
        ...
"""

from __future__ import annotations

from typing import Any, Generic, Optional, Protocol, TypeVar, runtime_checkable

T = TypeVar("T")


# ── Repository Interface ────────────────────────────────────────────────


@runtime_checkable
class IRepository(Protocol[T]):
    """Contract for data-access repositories.

    Every repository MUST implement at least these methods.
    Domain-specific repositories extend with additional queries.
    """

    def get_by_id(self, entity_id: int) -> Optional[T]:
        """Retrieve a single entity by its primary key."""
        ...

    def get_by_uuid(self, uuid: str) -> Optional[T]:
        """Retrieve a single entity by its UUID."""
        ...

    def create(self, entity: T) -> T:
        """Persist a new entity and return it with generated fields populated."""
        ...

    def update(self, entity: T) -> T:
        """Update an existing entity and return the updated version."""
        ...

    def soft_delete(self, entity_id: int) -> bool:
        """Mark an entity as deleted without removing from the database."""
        ...

    def hard_delete(self, entity_id: int) -> bool:
        """Permanently remove an entity from the database."""
        ...

    def exists(self, **kwargs: Any) -> bool:
        """Return True if an entity matching the given criteria exists."""
        ...

    def count(self, **kwargs: Any) -> int:
        """Return the count of entities matching the given criteria."""
        ...


# ── Service Interfaces ──────────────────────────────────────────────────


@runtime_checkable
class IAuthService(Protocol):
    """Contract for the authentication service."""

    def login(self, username: str, password: str) -> Any:
        """Authenticate a user and return a session/token result."""
        ...

    def logout(self, session_id: str) -> Any:
        """Invalidate the given session."""
        ...

    def verify_token(self, token: str) -> Any:
        """Verify and decode a JWT access token."""
        ...

    def refresh_token(self, refresh_token: str) -> Any:
        """Issue a new access token using a valid refresh token."""
        ...

    def change_password(
        self, user_id: int, old_password: str, new_password: str
    ) -> Any:
        """Change a user's password after verifying the old one."""
        ...

    def reset_password(self, token: str, new_password: str) -> Any:
        """Reset a user's password using a password-reset token."""
        ...


@runtime_checkable
class ICompanyService(Protocol):
    """Contract for company management."""

    def create_company(self, data: dict[str, Any]) -> Any:
        """Create a new company record."""
        ...

    def get_user_companies(self, user_id: int) -> Any:
        """Retrieve all companies accessible by a user."""
        ...

    def update_company(self, company_id: int, data: dict[str, Any]) -> Any:
        """Update company details."""
        ...

    def delete_company(self, company_id: int) -> Any:
        """Soft-delete a company."""
        ...


@runtime_checkable
class ILicenseService(Protocol):
    """Contract for the licensing subsystem."""

    def activate(self, license_key: str) -> Any:
        """Activate a license using the given key."""
        ...

    def validate(self) -> Any:
        """Check current license validity."""
        ...

    def is_feature_available(self, feature_name: str) -> bool:
        """Return True if the current license permits the given feature."""
        ...

    def get_license_info(self) -> Any:
        """Return metadata about the active license."""
        ...


@runtime_checkable
class IAuditService(Protocol):
    """Contract for the audit logging subsystem."""

    def log_action(
        self,
        action: str,
        entity_type: str,
        entity_id: Any,
        *,
        old_value: Optional[dict[str, Any]] = None,
        new_value: Optional[dict[str, Any]] = None,
        user_id: Optional[int] = None,
        company_id: Optional[int] = None,
    ) -> None:
        """Record an auditable action."""
        ...


@runtime_checkable
class IBackupService(Protocol):
    """Contract for the backup/restore subsystem."""

    def create_backup(self, backup_type: str = "manual") -> Any:
        """Create a backup of the current database."""
        ...

    def restore_backup(self, backup_path: str) -> Any:
        """Restore the database from a backup file."""
        ...

    def list_backups(self) -> Any:
        """List all available backups."""
        ...


@runtime_checkable
class ISyncService(Protocol):
    """Contract for the cloud sync subsystem."""

    def sync_now(self) -> Any:
        """Trigger an immediate sync cycle."""
        ...

    def get_sync_status(self) -> Any:
        """Return the current sync status."""
        ...

    def resolve_conflict(self, entity_type: str, entity_id: str, strategy: str) -> Any:
        """Resolve a sync conflict using the given strategy."""
        ...


@runtime_checkable
class INotificationService(Protocol):
    """Contract for the in-app notification system."""

    def send(
        self,
        user_id: int,
        title: str,
        message: str,
        notification_type: str = "info",
    ) -> Any:
        """Send a notification to a user."""
        ...

    def get_unread(self, user_id: int) -> Any:
        """Retrieve all unread notifications for a user."""
        ...

    def mark_read(self, notification_id: int) -> Any:
        """Mark a notification as read."""
        ...


@runtime_checkable
class IBackgroundService(Protocol):
    """Contract for the background job scheduler."""

    def schedule(
        self,
        job_name: str,
        callable_target: Any,
        interval_seconds: int,
        **kwargs: Any,
    ) -> Any:
        """Schedule a recurring background job."""
        ...

    def run_once(self, job_name: str, callable_target: Any, **kwargs: Any) -> Any:
        """Run a one-shot background task."""
        ...

    def cancel(self, job_name: str) -> Any:
        """Cancel a scheduled job."""
        ...

    def shutdown(self) -> None:
        """Shut down the scheduler gracefully."""
        ...


@runtime_checkable
class IPluginService(Protocol):
    """Contract for the plugin/module management system."""

    def discover_plugins(self) -> Any:
        """Scan the plugin directory and return available plugins."""
        ...

    def enable_plugin(self, plugin_id: str) -> Any:
        """Enable a discovered plugin."""
        ...

    def disable_plugin(self, plugin_id: str) -> Any:
        """Disable an active plugin."""
        ...

    def get_active_plugins(self) -> Any:
        """Return all currently active plugins."""
        ...
