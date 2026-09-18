"""
ZenithX ERP — API Authentication Provider
"""

import logging
from typing import Optional

from app.models.api_user import ApiUser
from app.repositories.api_user_repository import ApiUserRepository
from app.utils.crypto import verify_password
from app.core.exceptions import AuthenticationError

logger = logging.getLogger(__name__)

class ApiAuthProvider:
    """Authentication provider for isolated Web API access."""
    
    def __init__(self, api_user_repo: ApiUserRepository):
        self._api_user_repo = api_user_repo

    def authenticate(self, identifier: str, credential: str) -> bool:
        """Authenticate an API user by username or email and password."""
        user = self._api_user_repo.find_by_username(identifier)
        if not user:
            user = self._api_user_repo.find_by_email(identifier)
        if not user:
            logger.warning(f"API Authentication failed: Unknown user '{identifier}'")
            return False
            
        is_valid = verify_password(credential, user.password_hash)
        if not is_valid:
            logger.warning(f"API Authentication failed: Invalid password for '{identifier}'")
            return False
            
        logger.info(f"API Authentication successful for user '{identifier}'")
        return True

    def get_user_claims(self, identifier: str) -> dict:
        """Get standard claims to embed in the API JWT."""
        user = self._api_user_repo.find_by_username(identifier)
        if not user:
            user = self._api_user_repo.find_by_email(identifier)
        if not user:
            return {}
            
        return {
            "sub": user.id,
            "username": user.username,
            "type": "api"
        }
