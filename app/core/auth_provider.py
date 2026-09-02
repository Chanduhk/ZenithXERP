"""
ZenithX ERP — Authentication Provider Interface
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from app.core.result import Result
from app.models.user import User


@runtime_checkable
class IAuthProvider(Protocol):
    """Abstract interface for authentication mechanisms.
    
    Implementations of this protocol (e.g. LocalAuthProvider, LDAPAuthProvider)
    encapsulate the specific logic for verifying credentials.
    """
    
    def authenticate(self, identifier: str, credentials: Any) -> Result[User]:
        """Verify credentials and return the authenticated User if successful.
        
        Args:
            identifier: The principal identifier (username, email, or SPN).
            credentials: The secret (password, token, etc.).
            
        Returns:
            Result[User]: Success containing the User model, or Failure with error.
        """
        ...
