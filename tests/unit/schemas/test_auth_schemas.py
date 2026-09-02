"""
Tests for Auth Schemas
"""

import pytest
from pydantic import ValidationError

from app.schemas.auth import LoginRequest, SignupRequest, ResetPasswordRequest


def test_login_request_valid():
    req = LoginRequest(identifier="admin", password="password123")
    assert req.identifier == "admin"
    assert req.password == "password123"


def test_login_request_invalid():
    with pytest.raises(ValidationError):
        LoginRequest(identifier="ad", password="password")  # identifier too short


def test_signup_request_valid():
    req = SignupRequest(
        username="john_doe",
        email="john@example.com",
        password="SecurePassword123!",
        first_name="John",
        last_name="Doe",
    )
    assert req.username == "john_doe"
    assert req.email == "john@example.com"


def test_signup_request_invalid_username():
    with pytest.raises(ValidationError):
        SignupRequest(
            username="invalid user name!",
            email="john@example.com",
            password="SecurePassword123!",
            first_name="John",
            last_name="Doe",
        )


def test_reset_password_request_valid():
    req = ResetPasswordRequest(token="a" * 10, new_password="NewSecurePassword123!")
    assert req.token == "a" * 10
