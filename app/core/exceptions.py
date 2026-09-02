"""
ZenithX ERP — Custom Exception Hierarchy
"""
from typing import Any, Optional

class ZenithXError(Exception):
    def __init__(
        self,
        message: str = "An unexpected error occurred.",
        *,
        user_message: Optional[str] = None,
        error_code: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.user_message = user_message or message
        self.error_code = error_code
        self.details = details or {}

    def __repr__(self) -> str:
        parts = [f"{self.__class__.__name__}({self.message!r}"]
        if self.error_code:
            parts.append(f", error_code={self.error_code!r}")
        parts.append(")")
        return "".join(parts)

    def to_dict(self) -> dict[str, Any]:
        return {
            "error_type": self.__class__.__name__,
            "message": self.message,
            "user_message": self.user_message,
            "error_code": self.error_code,
            "details": self.details,
        }

class ConfigurationError(ZenithXError):
    """Raised when application configuration is invalid."""

class DatabaseError(ZenithXError):
    """Base class for database errors."""

class DatabaseConnectionError(DatabaseError):
    """Raised when the database cannot be reached."""

class MigrationError(DatabaseError):
    """Raised when a database migration fails."""

class IntegrityError(DatabaseError):
    """Raised when data integrity constraints fail."""

class EntityNotFoundError(DatabaseError):
    def __init__(self, entity_type: str, entity_id: Any = None, **kwargs: Any) -> None:
        message = f"{entity_type} not found"
        super().__init__(message, **kwargs)
        
class DuplicateResourceError(DatabaseError):
    def __init__(self, message: str = "Resource already exists.", **kwargs: Any) -> None:
        kwargs.setdefault("error_code", "DB_006")
        kwargs.setdefault("user_message", "A resource with this identifier already exists.")
        super().__init__(message, **kwargs)

class AuthenticationError(ZenithXError):
    """Base class for dormant authentication errors."""

class InvalidCredentialsError(AuthenticationError):
    """Raised for invalid credentials when authentication is enabled."""

class AccountLockedError(AuthenticationError):
    """Raised when an account is locked."""

class TokenExpiredError(AuthenticationError):
    """Raised when an authentication token is expired."""

class TokenInvalidError(AuthenticationError):
    """Raised when an authentication token is invalid."""

class InsufficientPermissionsError(AuthenticationError):
    """Raised when an operation is not permitted."""

class SessionExpiredError(AuthenticationError):
    """Raised when a dormant authentication session is expired."""

class ValidationError(ZenithXError):
    """Raised when business validation fails."""

class MultiValidationError(ZenithXError):
    """Raised when multiple validation errors need to be reported together."""

class LicenseError(ZenithXError):
    """Base class for license-related errors."""

class LicenseExpiredError(LicenseError):
    """Raised when a license is expired."""

class LicenseInvalidError(LicenseError):
    """Raised when a license is invalid."""

class FeatureLockedError(LicenseError):
    """Raised when a licensed feature is unavailable."""

class SyncError(ZenithXError):
    """Base class for synchronization errors."""

class SyncConflictError(SyncError):
    """Raised when synchronization detects conflicting changes."""

class ServiceError(ZenithXError):
    """Raised when a service-level operation fails."""

class BackupError(ZenithXError):
    """Raised when backup processing fails."""

class RestoreError(BackupError):
    """Raised when restore processing fails."""
