"""Registration, login, and current-user endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.v1.auth_dependencies import get_current_user
from app.core.security import JWTConfigurationError
from app.db.session import get_db
from app.models import User
from app.repositories.user_repository import (
    DuplicateEmailError,
    UserRepository,
)
from app.schemas.user import (
    AccessTokenRead,
    LoginRequest,
    UserRead,
    UserRegister,
)
from app.services.authentication import (
    AuthenticationService,
    InvalidCredentialsError,
)


router = APIRouter(tags=["authentication"])


def get_authentication_service(
    session: Annotated[Session, Depends(get_db)],
) -> AuthenticationService:
    return AuthenticationService(UserRepository(session))


@router.post(
    "/auth/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
def register(
    payload: UserRegister,
    service: Annotated[
        AuthenticationService,
        Depends(get_authentication_service),
    ],
) -> UserRead:
    try:
        return service.register(payload)
    except DuplicateEmailError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.post("/auth/login", response_model=AccessTokenRead)
def login(
    payload: LoginRequest,
    service: Annotated[
        AuthenticationService,
        Depends(get_authentication_service),
    ],
) -> AccessTokenRead:
    try:
        token, expires_in = service.login(payload)
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except JWTConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication is not configured",
        ) from exc
    return AccessTokenRead(access_token=token, expires_in=expires_in)


@router.get("/auth/me", response_model=UserRead)
def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> UserRead:
    return current_user
