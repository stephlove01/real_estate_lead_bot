"""Authenticated user listing endpoint."""

from math import ceil
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.v1.auth_dependencies import get_current_user
from app.db.session import get_db
from app.models import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserPage, UserRead
from app.services.authentication import UserManagementService


router = APIRouter(prefix="/users", tags=["users"])


def get_user_management_service(
    session: Annotated[Session, Depends(get_db)],
) -> UserManagementService:
    return UserManagementService(UserRepository(session))


@router.get("", response_model=UserPage)
def list_users(
    _: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        UserManagementService,
        Depends(get_user_management_service),
    ],
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
) -> UserPage:
    users, total = service.list_users(page=page, limit=limit)
    return UserPage(
        items=users,
        page=page,
        limit=limit,
        total=total,
        total_pages=ceil(total / limit),
    )
