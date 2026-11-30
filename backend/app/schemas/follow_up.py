"""Pydantic request and response schemas for follow-up management."""

from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


FollowUpType = Literal[
    "CALL",
    "EMAIL",
    "WHATSAPP",
    "MEETING",
    "PROPERTY_VIEWING",
    "OTHER",
]
FollowUpStatus = Literal["PENDING", "COMPLETED", "CANCELLED"]


def _validate_timezone(value: datetime | None) -> datetime | None:
    if value is None:
        raise ValueError("scheduled_at cannot be null")
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("scheduled_at must include a timezone")
    return value.astimezone(timezone.utc)


class FollowUpCreate(BaseModel):
    """Request body for creating a pending follow-up."""

    model_config = ConfigDict(extra="forbid")

    lead_id: UUID
    type: FollowUpType
    scheduled_at: datetime
    assigned_to: UUID | None = None
    notes: str | None = None

    @field_validator("scheduled_at")
    @classmethod
    def validate_scheduled_at(cls, value: datetime) -> datetime:
        return _validate_timezone(value)


class FollowUpPatch(BaseModel):
    """Permitted partial updates to a pending follow-up."""

    model_config = ConfigDict(extra="forbid")

    type: FollowUpType | None = None
    scheduled_at: datetime | None = None
    assigned_to: UUID | None = None
    notes: str | None = None

    @field_validator("type", mode="before")
    @classmethod
    def reject_null_type(cls, value: object) -> object:
        if value is None:
            raise ValueError("type cannot be null")
        return value

    @field_validator("scheduled_at")
    @classmethod
    def validate_scheduled_at(cls, value: datetime | None) -> datetime:
        return _validate_timezone(value)

    @model_validator(mode="after")
    def require_update(self) -> "FollowUpPatch":
        if not self.model_fields_set:
            raise ValueError("at least one field must be provided")
        return self


class FollowUpRead(BaseModel):
    """Public follow-up representation."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: str
    lead_id: str
    assigned_to: str | None
    type: FollowUpType
    scheduled_at: datetime
    completed_at: datetime | None
    status: FollowUpStatus
    notes: str | None
    created_at: datetime
    updated_at: datetime


class FollowUpPage(BaseModel):
    """Paginated follow-ups for a lead."""

    model_config = ConfigDict(extra="forbid")

    items: list[FollowUpRead]
    page: int
    limit: int
    total: int
    total_pages: int
