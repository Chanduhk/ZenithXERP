"""
ZenithX ERP — Authentication Schemas

Pydantic validation models for the authentication subsystem.
"""

from __future__ import annotations

import re
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class LoginRequest(BaseModel):
    """Schema for user login credentials."""
    
    identifier: str = Field(
        ...,
        min_length=3,
        max_length=255,
        description="Username or Email",
    )
    password: str = Field(
        ...,
        min_length=1,
        description="Plain text password",
    )
    device_info: Optional[str] = Field(None, max_length=255)
    ip_address: Optional[str] = Field(None, max_length=50)


class SignupRequest(BaseModel):
    """Schema for new user registration."""
    
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    
    @field_validator("username")
    def validate_username(cls, v: str) -> str:
        if not re.match(r"^[a-zA-Z0-9_.-]+$", v):
            raise ValueError("Username can only contain alphanumeric characters, underscores, dots, and hyphens.")
        return v


class ChangePasswordRequest(BaseModel):
    """Schema for changing password when already logged in."""
    
    old_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)


class ForgotPasswordRequest(BaseModel):
    """Schema for requesting a password reset."""
    
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    """Schema for resetting password with a token."""
    
    token: str = Field(..., min_length=10)
    new_password: str = Field(..., min_length=8, max_length=128)


class TokenPayload(BaseModel):
    """Schema for data encoded in JWT."""
    
    sub: str = Field(..., description="Subject (User UUID)")
    exp: int = Field(..., description="Expiration timestamp")
    iat: int = Field(..., description="Issued at timestamp")
    type: str = Field(default="access", description="Token type (access or refresh)")
    session_id: Optional[str] = Field(None, description="Linked session UUID")
    
    model_config = ConfigDict(extra="allow")


class AuthResponse(BaseModel):
    """Schema for successful authentication response."""
    
    access_token: str
    refresh_token: str
    token_type: str = "Bearer"
    expires_in: int
    user: dict  # Basic user info
    requires_password_change: bool = False
