"""Pydantic request and response schemas for authentication and users."""

import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _normalize_email(value: str) -> str:
    email = value.strip().lower()
    if not _EMAIL_PATTERN.fullmatch(email):
        raise ValueError("email must be a valid email address")
    return email


def _validate_password_length(value: str) -> str:
    if len(value.encode("utf-8")) > 72:
        raise ValueError("password must be no more than 72 UTF-8 bytes")
    return value


class UserRegister(BaseModel):
    """Request body for registering an account."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=150)
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        name = value.strip()
        if not name:
            raise ValueError("name must not be blank")
        return name

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _normalize_email(value)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return _validate_password_length(value)


class LoginRequest(BaseModel):
    """Request body for logging in."""

    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _normalize_email(value)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return _validate_password_length(value)


class UserRead(BaseModel):
    """Safe public user profile; intentionally excludes credential data."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: str
    name: str
    email: str
    account_status: str
    created_at: datetime
    updated_at: datetime


class AccessTokenRead(BaseModel):
    """JWT access-token response."""

    model_config = ConfigDict(extra="forbid")

    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserPage(BaseModel):
    """Paginated safe user profiles."""

    model_config = ConfigDict(extra="forbid")

    items: list[UserRead]
    page: int
    limit: int
    total: int
    total_pages: int
