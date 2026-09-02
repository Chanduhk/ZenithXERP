"""
ZenithX ERP — Cryptographic Utilities

Wrappers around bcrypt and JWT for consistent usage across the application.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import platform
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import bcrypt
import jwt

logger = logging.getLogger("app.security")


# ── Password Hashing ────────────────────────────────────────────────────


def hash_password(password: str, rounds: int = 12) -> str:
    """Hash a password using bcrypt.

    Args:
        password: The plaintext password.
        rounds: The bcrypt cost factor (default 12).

    Returns:
        The bcrypt hash as a string.
    """
    salt = bcrypt.gensalt(rounds=rounds)
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against its bcrypt hash.

    Args:
        password: The plaintext password to verify.
        password_hash: The stored bcrypt hash.

    Returns:
        ``True`` if the password matches.
    """
    try:
        return bcrypt.checkpw(
            password.encode("utf-8"),
            password_hash.encode("utf-8"),
        )
    except (ValueError, TypeError):
        logger.warning("Password verification failed due to invalid hash format.")
        return False


# ── JWT Tokens ──────────────────────────────────────────────────────────


def create_access_token(
    payload: dict[str, Any],
    secret: str,
    algorithm: str = "HS256",
    expiry_minutes: int = 60,
) -> str:
    """Create a JWT access token.

    Args:
        payload: Claims to include in the token.
        secret: The signing secret.
        algorithm: JWT algorithm (default HS256).
        expiry_minutes: Token lifetime in minutes.

    Returns:
        The encoded JWT string.
    """
    now = datetime.now(timezone.utc)
    claims = {
        **payload,
        "iat": now,
        "exp": now + timedelta(minutes=expiry_minutes),
        "jti": uuid.uuid4().hex,
        "type": "access",
    }
    return jwt.encode(claims, secret, algorithm=algorithm)


def create_refresh_token(
    user_id: int,
    secret: str,
    algorithm: str = "HS256",
    expiry_days: int = 30,
) -> str:
    """Create a JWT refresh token.

    Args:
        user_id: The user's primary key.
        secret: The signing secret.
        algorithm: JWT algorithm.
        expiry_days: Token lifetime in days.

    Returns:
        The encoded JWT string.
    """
    now = datetime.now(timezone.utc)
    claims = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(days=expiry_days),
        "jti": uuid.uuid4().hex,
        "type": "refresh",
    }
    return jwt.encode(claims, secret, algorithm=algorithm)


def decode_token(
    token: str,
    secret: str,
    algorithm: str = "HS256",
) -> Optional[dict[str, Any]]:
    """Decode and verify a JWT token.

    Args:
        token: The encoded JWT string.
        secret: The signing secret.
        algorithm: Expected algorithm.

    Returns:
        The decoded claims dictionary, or ``None`` if invalid/expired.
    """
    try:
        return jwt.decode(token, secret, algorithms=[algorithm])
    except jwt.ExpiredSignatureError:
        logger.debug("Token has expired.")
        return None
    except jwt.InvalidTokenError as e:
        logger.warning("Invalid token: %s", e)
        return None


# ── Token Generation ────────────────────────────────────────────────────


def generate_otp(length: int = 6) -> str:
    """Generate a numeric OTP of the given length."""
    max_value = 10 ** length - 1
    otp = secrets.randbelow(max_value)
    return str(otp).zfill(length)


def generate_token(length: int = 64) -> str:
    """Generate a URL-safe random token."""
    return secrets.token_urlsafe(length)


def generate_license_key() -> str:
    """Generate a license key in XXXXX-XXXXX-XXXXX-XXXXX-XXXXX format."""
    chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    parts: list[str] = []
    for _ in range(5):
        segment = "".join(secrets.choice(chars) for _ in range(5))
        parts.append(segment)
    return "-".join(parts)


# ── Machine Identification ──────────────────────────────────────────────


def get_machine_id() -> str:
    """Generate a stable machine identifier from hardware characteristics.

    This is NOT cryptographically secure for DRM — it's a best-effort
    identifier for device registration.

    Returns:
        A SHA-256 hex digest based on platform details.
    """
    components = [
        platform.node(),
        platform.machine(),
        platform.processor(),
        platform.system(),
    ]
    raw = "|".join(components)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


# ── Checksums ───────────────────────────────────────────────────────────


def file_checksum(file_path: str, algorithm: str = "sha256") -> str:
    """Compute the hash checksum of a file.

    Args:
        file_path: Path to the file.
        algorithm: Hash algorithm (default sha256).

    Returns:
        The hex digest of the file's contents.
    """
    h = hashlib.new(algorithm)
    with open(file_path, "rb") as f:
        while True:
            chunk = f.read(8192)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def constant_time_compare(a: str, b: str) -> bool:
    """Compare two strings in constant time to prevent timing attacks."""
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))
