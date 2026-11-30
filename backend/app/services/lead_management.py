"""Lead management use cases."""

from collections.abc import Mapping
from decimal import Decimal

from app.models import Lead
from app.repositories.lead_repository import LeadRepository
from app.schemas.lead import LeadCreate, LeadPatch
from app.services.lead_scoring import score_lead


_SCORING_FIELDS = {
    "name",
    "email",
    "phone",
    "property_type",
    "transaction_type",
    "preferred_location",
    "location_scope",
    "bedrooms",
    "property_size_sqm",
    "budget_min",
    "budget_max",
    "budget_is_approximate",
    "preferred_timeline",
}


class LeadDataError(ValueError):
    """Raised when a valid partial update conflicts with existing lead data."""


class LeadManagementService:
    """Coordinate lead validation, scoring, and repository operations."""

    def __init__(self, repository: LeadRepository) -> None:
        self._repository = repository

    def create(self, payload: LeadCreate) -> Lead:
        lead = Lead(**payload.model_dump())
        score_lead(lead)
        return self._repository.create(lead)

    def list(
        self,
        *,
        page: int,
        limit: int,
        classification: str | None = None,
        transaction_type: str | None = None,
        status: str | None = None,
        search: str | None = None,
    ) -> tuple[list[Lead], int]:
        return self._repository.list_leads(
            page=page,
            page_size=limit,
            classification=classification,
            transaction_type=transaction_type,
            status=status,
            search=search,
        )

    def get(self, lead_id: str) -> Lead | None:
        return self._repository.get_by_id(lead_id)

    def update(self, lead_id: str, payload: LeadPatch) -> Lead | None:
        lead = self._repository.get_by_id(lead_id)
        if lead is None:
            return None

        updates: Mapping[str, object] = payload.model_dump(exclude_unset=True)
        budget_min = updates.get("budget_min", lead.budget_min)
        budget_max = updates.get("budget_max", lead.budget_max)
        if (
            isinstance(budget_min, Decimal)
            and isinstance(budget_max, Decimal)
            and budget_min > budget_max
        ):
            raise LeadDataError("budget_min cannot exceed budget_max")

        updated_lead = self._repository.update(lead_id, updates)
        if updated_lead is None:
            return None

        if _SCORING_FIELDS.intersection(updates):
            result = score_lead(updated_lead)
            saved_lead = self._repository.save_score(
                updated_lead.id,
                score=result.score,
                classification=result.classification,
                score_reason=result.reason,
            )
            if saved_lead is None:
                raise RuntimeError("Lead disappeared while saving its score")
            return saved_lead

        return updated_lead
