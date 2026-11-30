"""Lead management endpoints."""

from math import ceil
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.lead_repository import LeadRepository
from app.schemas.lead import (
    LeadClassification,
    LeadCreate,
    LeadPage,
    LeadPatch,
    LeadRead,
    LeadStatus,
    TransactionType,
)
from app.services.lead_management import LeadDataError, LeadManagementService


router = APIRouter(prefix="/leads", tags=["leads"])


def get_lead_management_service(
    session: Annotated[Session, Depends(get_db)],
) -> LeadManagementService:
    return LeadManagementService(LeadRepository(session))


@router.post("", response_model=LeadRead, status_code=status.HTTP_201_CREATED)
def create_lead(
    payload: LeadCreate,
    service: Annotated[LeadManagementService, Depends(get_lead_management_service)],
) -> LeadRead:
    return service.create(payload)


@router.get("", response_model=LeadPage)
def list_leads(
    service: Annotated[LeadManagementService, Depends(get_lead_management_service)],
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    classification: LeadClassification | None = None,
    transaction_type: TransactionType | None = None,
    status_filter: LeadStatus | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None, min_length=1, max_length=255),
) -> LeadPage:
    leads, total = service.list(
        page=page,
        limit=limit,
        classification=classification,
        transaction_type=transaction_type,
        status=status_filter,
        search=search,
    )
    return LeadPage(
        items=leads,
        page=page,
        limit=limit,
        total=total,
        total_pages=ceil(total / limit),
    )


@router.get("/{lead_id}", response_model=LeadRead)
def get_lead(
    lead_id: UUID,
    service: Annotated[LeadManagementService, Depends(get_lead_management_service)],
) -> LeadRead:
    lead = service.get(str(lead_id))
    if lead is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found",
        )
    return lead


@router.patch("/{lead_id}", response_model=LeadRead)
def update_lead(
    lead_id: UUID,
    payload: LeadPatch,
    service: Annotated[LeadManagementService, Depends(get_lead_management_service)],
) -> LeadRead:
    try:
        lead = service.update(str(lead_id), payload)
    except LeadDataError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    if lead is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lead not found",
        )
    return lead
