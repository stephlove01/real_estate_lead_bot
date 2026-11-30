"""Pydantic request and response schemas for lead management."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


PropertyType = Literal[
    "APARTMENT",
    "HOUSE",
    "DUPLEX",
    "TERRACE",
    "DETACHED_HOUSE",
    "LAND",
    "COMMERCIAL",
    "OFFICE",
    "OTHER",
    "UNKNOWN",
]
TransactionType = Literal["BUY", "RENT", "LEASE"]
LocationScope = Literal["SPECIFIC", "GENERAL"]
PreferredTimeline = Literal[
    "IMMEDIATE",
    "WITHIN_1_MONTH",
    "WITHIN_3_MONTHS",
    "WITHIN_6_MONTHS",
    "RESEARCHING",
    "UNKNOWN",
]
LeadStatus = Literal[
    "NEW",
    "QUALIFYING",
    "QUALIFIED",
    "ASSIGNED",
    "CONTACTED",
    "ENGAGED",
    "VIEWING_SCHEDULED",
    "NEGOTIATING",
    "NURTURE",
    "CONVERTED",
    "LOST",
]
LeadClassification = Literal["HOT", "WARM", "COLD"]


class LeadInput(BaseModel):
    """Fields accepted for new leads and partial lead updates."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    name: str | None = Field(default=None, max_length=150)
    email: str | None = Field(default=None, max_length=254)
    phone: str | None = Field(default=None, max_length=32)
    property_type: PropertyType | None = None
    transaction_type: TransactionType | None = None
    preferred_location: str | None = Field(
        default=None,
        max_length=255,
        validation_alias=AliasChoices("location", "preferred_location"),
        serialization_alias="location",
    )
    location_scope: LocationScope | None = None
    bedrooms: int | None = Field(default=None, ge=0)
    property_size_sqm: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=10,
        decimal_places=2,
    )
    budget_min: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=15,
        decimal_places=2,
    )
    budget_max: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=15,
        decimal_places=2,
    )
    budget_is_approximate: bool | None = None
    currency: str | None = Field(
        default=None,
        min_length=3,
        max_length=3,
        pattern="^[A-Z]{3}$",
    )
    preferred_timeline: PreferredTimeline | None = Field(
        default=None,
        validation_alias=AliasChoices("timeline", "preferred_timeline"),
        serialization_alias="timeline",
    )
    status: LeadStatus | None = None
    lead_source: str | None = Field(
        default=None,
        max_length=50,
        validation_alias=AliasChoices("source", "lead_source"),
        serialization_alias="source",
    )

    @model_validator(mode="after")
    def validate_budget_range(self) -> "LeadInput":
        if (
            self.budget_min is not None
            and self.budget_max is not None
            and self.budget_min > self.budget_max
        ):
            raise ValueError("budget_min cannot exceed budget_max")
        return self


class LeadCreate(LeadInput):
    """Validated request body for creating a lead."""

    status: LeadStatus = "NEW"


class LeadPatch(LeadInput):
    """Validated partial update; omitted fields remain unchanged."""

    status: LeadStatus | None = None

    @field_validator("status", mode="before")
    @classmethod
    def reject_null_status(cls, value: object) -> object:
        if value is None:
            raise ValueError("status cannot be null")
        return value


class LeadRead(LeadInput):
    """Public lead representation; excludes unrelated user data."""

    model_config = ConfigDict(
        extra="forbid",
        from_attributes=True,
        populate_by_name=True,
    )

    id: str
    score: int
    classification: LeadClassification
    score_reason: str | None
    last_contacted_at: datetime | None
    created_at: datetime
    updated_at: datetime
    status: LeadStatus


class LeadPage(BaseModel):
    """Paginated lead search results."""

    model_config = ConfigDict(extra="forbid")

    items: list[LeadRead]
    page: int
    limit: int
    total: int
    total_pages: int
