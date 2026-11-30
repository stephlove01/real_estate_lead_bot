"""Password hashing and JWT access-token helpers."""

from datetime import datetime, timedelta, timezone
from uuid import UUID

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings


_PASSWORD_CONTEXT = CryptContext(schemes=["bcrypt"], deprecated="auto")
_JWT_PLACEHOLDERS = {
    "change-me",
    "change-me-to-a-long-random-string",
}


class JWTConfigurationError(RuntimeError):
    """Raised when JWT settings are missing or unsafe."""


class InvalidAccessTokenError(ValueError):
    """Raised when an access token is malformed, expired, or invalid."""


def hash_password(password: str) -> str:
    """Return a one-way bcrypt hash for a plaintext password."""
    return _PASSWORD_CONTEXT.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against a stored bcrypt hash."""
    try:
        return _PASSWORD_CONTEXT.verify(password, password_hash)
    except (TypeError, ValueError):
        return False


def create_access_token(subject: str) -> str:
    """Create a signed access token using the configured JWT settings."""
    secret = _get_jwt_secret()
    expires_in = settings.access_token_expire_minutes
    if expires_in <= 0:
        raise JWTConfigurationError(
            "ACCESS_TOKEN_EXPIRE_MINUTES must be greater than zero"
        )
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=expires_in)
    return jwt.encode(
        {"sub": subject, "exp": expires_at},
        secret,
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str) -> str:
    """Validate a token and return its UUID subject."""
    secret = _get_jwt_secret()
    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=[settings.jwt_algorithm],
        )
    except JWTError as exc:
        raise InvalidAccessTokenError("Invalid or expired access token") from exc

    subject = payload.get("sub")
    try:
        return str(UUID(subject))
    except (TypeError, ValueError) as exc:
        raise InvalidAccessTokenError("Invalid access token subject") from exc


def _get_jwt_secret() -> str:
    secret = settings.jwt_secret.strip()
    if (
        not secret
        or secret.lower() in _JWT_PLACEHOLDERS
        or secret.lower().startswith("change-me-")
        or len(secret.encode("utf-8")) < 32
    ):
        raise JWTConfigurationError(
            "Configure a non-placeholder JWT_SECRET of at least 32 bytes"
        )
    return secret
