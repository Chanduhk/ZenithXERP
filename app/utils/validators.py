"""
ZenithX ERP — Input Validators

Pure validation functions with no side effects. Each function returns
a tuple of ``(is_valid: bool, error_message: str | None)``.

Usage:
    from app.utils.validators import validate_email, validate_gstin

    ok, err = validate_email("user@example.com")
    if not ok:
        raise ValidationError(err, field="email")
"""

from __future__ import annotations

import re
from typing import Optional

from app.core.constants import AppConstants

# ── Pre-compiled patterns (compiled once at import time) ─────────────────

_EMAIL_REGEX = re.compile(
    r"^[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9]"
    r"(?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"
    r"(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$"
)

_GSTIN_REGEX = re.compile(
    r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$"
)

_PAN_REGEX = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]{1}$")

_IFSC_REGEX = re.compile(r"^[A-Z]{4}0[A-Z0-9]{6}$")

_PHONE_REGEX = re.compile(r"^\+?[1-9]\d{1,14}$")

_PINCODE_REGEX = re.compile(r"^[1-9][0-9]{5}$")

_USERNAME_REGEX = re.compile(r"^[a-zA-Z][a-zA-Z0-9._-]*$")

ValidationResult = tuple[bool, Optional[str]]


def validate_email(email: str) -> ValidationResult:
    """Validate an email address."""
    if not email or not email.strip():
        return False, "Email is required."
    email = email.strip()
    if len(email) > 255:
        return False, "Email must not exceed 255 characters."
    if not _EMAIL_REGEX.match(email):
        return False, "Please enter a valid email address."
    return True, None


def validate_username(username: str) -> ValidationResult:
    """Validate a username."""
    if not username or not username.strip():
        return False, "Username is required."
    username = username.strip()
    if len(username) < AppConstants.MIN_USERNAME_LENGTH:
        return False, f"Username must be at least {AppConstants.MIN_USERNAME_LENGTH} characters."
    if len(username) > AppConstants.MAX_USERNAME_LENGTH:
        return False, f"Username must not exceed {AppConstants.MAX_USERNAME_LENGTH} characters."
    if not _USERNAME_REGEX.match(username):
        return False, "Username must start with a letter and contain only letters, digits, dots, underscores, or hyphens."
    return True, None


def validate_password(password: str) -> ValidationResult:
    """Validate password strength."""
    if not password:
        return False, "Password is required."
    if len(password) < AppConstants.MIN_PASSWORD_LENGTH:
        return False, f"Password must be at least {AppConstants.MIN_PASSWORD_LENGTH} characters."
    if len(password) > AppConstants.MAX_PASSWORD_LENGTH:
        return False, f"Password must not exceed {AppConstants.MAX_PASSWORD_LENGTH} characters."
    if AppConstants.PASSWORD_REQUIRE_UPPERCASE and not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."
    if AppConstants.PASSWORD_REQUIRE_LOWERCASE and not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."
    if AppConstants.PASSWORD_REQUIRE_DIGIT and not re.search(r"\d", password):
        return False, "Password must contain at least one digit."
    if AppConstants.PASSWORD_REQUIRE_SPECIAL:
        special_escaped = re.escape(AppConstants.PASSWORD_SPECIAL_CHARACTERS)
        if not re.search(f"[{special_escaped}]", password):
            return False, "Password must contain at least one special character."
    return True, None


def calculate_password_strength(password: str) -> int:
    """Calculate password strength on a scale of 0-4.

    Returns:
        0 = Very Weak, 1 = Weak, 2 = Fair, 3 = Strong, 4 = Very Strong
    """
    if not password:
        return 0
    score = 0
    if len(password) >= 8:
        score += 1
    if len(password) >= 12:
        score += 1
    if re.search(r"[A-Z]", password) and re.search(r"[a-z]", password):
        score += 1
    if re.search(r"\d", password):
        score += 1
    special_escaped = re.escape(AppConstants.PASSWORD_SPECIAL_CHARACTERS)
    if re.search(f"[{special_escaped}]", password):
        score += 1
    return min(score, 4)


def validate_phone(phone: str) -> ValidationResult:
    """Validate a phone number (E.164 or Indian 10-digit)."""
    if not phone or not phone.strip():
        return False, "Phone number is required."
    phone = phone.strip().replace(" ", "").replace("-", "")
    if not _PHONE_REGEX.match(phone):
        return False, "Please enter a valid phone number."
    digits_only = phone.lstrip("+")
    if len(digits_only) < AppConstants.PHONE_MIN_LENGTH:
        return False, f"Phone number must be at least {AppConstants.PHONE_MIN_LENGTH} digits."
    if len(digits_only) > AppConstants.PHONE_MAX_LENGTH:
        return False, f"Phone number must not exceed {AppConstants.PHONE_MAX_LENGTH} digits."
    return True, None


def validate_gstin(gstin: str) -> ValidationResult:
    """Validate an Indian GSTIN (Goods and Services Tax Identification Number)."""
    if not gstin or not gstin.strip():
        return False, "GSTIN is required."
    gstin = gstin.strip().upper()
    if len(gstin) != AppConstants.GSTIN_LENGTH:
        return False, f"GSTIN must be exactly {AppConstants.GSTIN_LENGTH} characters."
    if not _GSTIN_REGEX.match(gstin):
        return False, "Please enter a valid GSTIN."
    # Validate state code
    state_code = gstin[:2]
    if state_code not in AppConstants.GST_STATE_CODES:
        return False, f"Invalid GST state code: {state_code}."
    return True, None


def validate_pan(pan: str) -> ValidationResult:
    """Validate an Indian PAN (Permanent Account Number)."""
    if not pan or not pan.strip():
        return False, "PAN is required."
    pan = pan.strip().upper()
    if len(pan) != AppConstants.PAN_LENGTH:
        return False, f"PAN must be exactly {AppConstants.PAN_LENGTH} characters."
    if not _PAN_REGEX.match(pan):
        return False, "Please enter a valid PAN."
    return True, None


def validate_ifsc(ifsc: str) -> ValidationResult:
    """Validate an Indian IFSC (Indian Financial System Code)."""
    if not ifsc or not ifsc.strip():
        return False, "IFSC code is required."
    ifsc = ifsc.strip().upper()
    if len(ifsc) != AppConstants.IFSC_LENGTH:
        return False, f"IFSC must be exactly {AppConstants.IFSC_LENGTH} characters."
    if not _IFSC_REGEX.match(ifsc):
        return False, "Please enter a valid IFSC code."
    return True, None


def validate_pincode(pincode: str) -> ValidationResult:
    """Validate an Indian PIN code."""
    if not pincode or not pincode.strip():
        return False, "PIN code is required."
    pincode = pincode.strip()
    if not _PINCODE_REGEX.match(pincode):
        return False, "Please enter a valid 6-digit PIN code."
    return True, None


def validate_required(value: Optional[str], field_name: str) -> ValidationResult:
    """Validate that a required field is not empty."""
    if not value or not value.strip():
        return False, f"{field_name} is required."
    return True, None


def validate_max_length(value: str, max_length: int, field_name: str) -> ValidationResult:
    """Validate that a string does not exceed *max_length*."""
    if len(value) > max_length:
        return False, f"{field_name} must not exceed {max_length} characters."
    return True, None
