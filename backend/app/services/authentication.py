"""Authentication and user-listing use cases."""

from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.models import User
from app.repositories.user_repository import (
    DuplicateEmailError,
    UserRepository,
)
from app.schemas.user import LoginRequest, UserRegister


class InvalidCredentialsError(ValueError):
    """Raised when supplied login credentials are invalid."""


class AuthenticationService:
    """Coordinate registration and credential verification."""

    def __init__(self, repository: UserRepository) -> None:
        self._repository = repository

    def register(self, payload: UserRegister) -> User:
        user = User(
            name=payload.name,
            email=payload.email,
            password_hash=hash_password(payload.password),
            role="SALES_AGENT",
            account_status="ACTIVE",
        )
        return self._repository.create(user)

    def login(self, payload: LoginRequest) -> tuple[str, int]:
        user = self._repository.get_by_email(payload.email)
        if (
            user is None
            or user.account_status != "ACTIVE"
            or not verify_password(payload.password, user.password_hash)
        ):
            raise InvalidCredentialsError("Invalid email or password")

        return (
            create_access_token(user.id),
            settings.access_token_expire_minutes * 60,
        )


class UserManagementService:
    """Coordinate paginated safe user listings."""

    def __init__(self, repository: UserRepository) -> None:
        self._repository = repository

    def list_users(
        self,
        *,
        page: int,
        limit: int,
    ) -> tuple[list[User], int]:
        return self._repository.list_users(page=page, limit=limit)
