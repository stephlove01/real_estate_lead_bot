"""Follow-up management endpoints."""

from math import ceil
from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.models import FollowUp
from app.db.session import get_db
from app.repositories.follow_up_repository import FollowUpRepository
from app.schemas.follow_up import (
    FollowUpCreate,
    FollowUpPage,
    FollowUpPatch,
    FollowUpRead,
)
from app.services.follow_up_management import (
    FollowUpAssigneeNotFoundError,
    FollowUpManagementService,
    FollowUpTransitionError,
)


router = APIRouter(tags=["follow-ups"])


def get_follow_up_management_service(
    session: Annotated[Session, Depends(get_db)],
) -> FollowUpManagementService:
    return FollowUpManagementService(FollowUpRepository(session))


@router.post(
    "/follow-ups",
    response_model=FollowUpRead,
    status_code=status.HTTP_201_CREATED,
)
def create_follow_up(
    payload: FollowUpCreate,
    service: Annotated[
        FollowUpManagementService,
        Depends(get_follow_up_management_service),
    ],
) -> FollowUpRead:
    try:
        follow_up = service.create(payload)
    except FollowUpAssigneeNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    if follow_up is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found",
        )
    return follow_up


@router.get(
    "/follow-ups/{follow_up_id}",
    response_model=FollowUpRead,
)
def get_follow_up(
    follow_up_id: UUID,
    service: Annotated[
        FollowUpManagementService,
        Depends(get_follow_up_management_service),
    ],
) -> FollowUpRead:
    follow_up = service.get(str(follow_up_id))
    if follow_up is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Follow-up not found",
        )
    return follow_up


@router.get(
    "/leads/{lead_id}/follow-ups",
    response_model=FollowUpPage,
)
def list_lead_follow_ups(
    lead_id: UUID,
    service: Annotated[
        FollowUpManagementService,
        Depends(get_follow_up_management_service),
    ],
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
) -> FollowUpPage:
    result = service.list_for_lead(str(lead_id), page=page, limit=limit)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found",
        )
    follow_ups, total = result
    return FollowUpPage(
        items=follow_ups,
        page=page,
        limit=limit,
        total=total,
        total_pages=ceil(total / limit),
    )


@router.patch(
    "/follow-ups/{follow_up_id}",
    response_model=FollowUpRead,
)
def update_follow_up(
    follow_up_id: UUID,
    payload: FollowUpPatch,
    service: Annotated[
        FollowUpManagementService,
        Depends(get_follow_up_management_service),
    ],
) -> FollowUpRead:
    try:
        follow_up = service.update(str(follow_up_id), payload)
    except FollowUpAssigneeNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except FollowUpTransitionError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    if follow_up is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Follow-up not found",
        )
    return follow_up


@router.post(
    "/follow-ups/{follow_up_id}/complete",
    response_model=FollowUpRead,
)
def complete_follow_up(
    follow_up_id: UUID,
    service: Annotated[
        FollowUpManagementService,
        Depends(get_follow_up_management_service),
    ],
) -> FollowUpRead:
    return _apply_transition(
        lambda: service.complete(str(follow_up_id)),
    )


@router.post(
    "/follow-ups/{follow_up_id}/cancel",
    response_model=FollowUpRead,
)
def cancel_follow_up(
    follow_up_id: UUID,
    service: Annotated[
        FollowUpManagementService,
        Depends(get_follow_up_management_service),
    ],
) -> FollowUpRead:
    return _apply_transition(
        lambda: service.cancel(str(follow_up_id)),
    )


def _apply_transition(
    operation: Callable[[], FollowUp | None],
) -> FollowUp:
    try:
        follow_up = operation()
    except FollowUpTransitionError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    if follow_up is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Follow-up not found",
        )
    return follow_up
