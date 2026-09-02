"""
ZenithX ERP — User Repository
"""

from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session
from app.database.session import DatabaseSession
from app.models.user import User
from app.repositories.base_repository import BaseRepository


class UserRepository(BaseRepository[User]):
    """Data-access layer for ``User`` entities."""

    def __init__(self, session: Session) -> None:
        super().__init__(User, session)

    def find_by_username(self, username: str) -> Optional[User]:
        """Find a user by their unique username (case-insensitive)."""
        from sqlalchemy import func
        return self._find_one(func.lower(User.username) == username.lower())

    def find_by_email(self, email: str) -> Optional[User]:
        """Find a user by their email address (case-insensitive)."""
        from sqlalchemy import func
        return self._find_one(func.lower(User.email) == email.lower())

    def find_by_phone(self, phone: str) -> Optional[User]:
        """Find a user by their phone number."""
        return self._find_one(User.phone == phone)

    def find_active_users(self) -> list[User]:
        """Return all active (non-deleted, non-deactivated) users."""
        return self._find_many(User.is_active == True)  # noqa: E712

    def find_by_role(self, role_id: str) -> list[User]:
        """Return all users assigned to a given role."""
        return self._find_many(User.role_id == role_id)

    def find_by_verification_token(self, token: str) -> Optional[User]:
        """Find a user by their email verification token."""
        return self._find_one(User.verification_token == token)

    def find_by_reset_token(self, token: str) -> Optional[User]:
        """Find a user by their password-reset token."""
        return self._find_one(User.password_reset_token == token)

    def username_exists(self, username: str) -> bool:
        """Check if a username is already taken (case-insensitive)."""
        return self.find_by_username(username) is not None

    def email_exists(self, email: str) -> bool:
        """Check if an email is already registered (case-insensitive)."""
        return self.find_by_email(email) is not None

    def increment_failed_attempts(self, user_id: str) -> Optional[int]:
        """Increment and return the failed login attempt count."""
        user = self._session.get(User, user_id)
        if user is None:
            return None
        user.failed_login_attempts += 1
        self._session.flush()
        count = user.failed_login_attempts
        return count

    def reset_failed_attempts(self, user_id: str) -> None:
        """Reset the failed login attempt counter to zero."""
        user = self._session.get(User, user_id)
        if user:
            user.failed_login_attempts = 0
            user.locked_until = None
            self._session.flush()


