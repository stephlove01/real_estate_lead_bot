"""Follow-up management use cases."""

from datetime import datetime

from app.db.base import utc_now
from app.models import FollowUp
from app.repositories.follow_up_repository import FollowUpRepository
from app.schemas.follow_up import FollowUpCreate, FollowUpPatch


class FollowUpAssigneeNotFoundError(ValueError):
    """Raised when a follow-up references a missing user."""


class FollowUpTransitionError(ValueError):
    """Raised when a follow-up cannot be changed from its current status."""


class FollowUpManagementService:
    """Coordinate follow-up validation, transitions, and persistence."""

    def __init__(self, repository: FollowUpRepository) -> None:
        self._repository = repository

    def create(self, payload: FollowUpCreate) -> FollowUp | None:
        lead_id = str(payload.lead_id)
        if not self._repository.lead_exists(lead_id):
            return None

        assigned_to = (
            str(payload.assigned_to)
            if payload.assigned_to is not None
            else None
        )
        if assigned_to is not None and not self._repository.user_exists(assigned_to):
            raise FollowUpAssigneeNotFoundError("Assigned user not found")

        return self._repository.create(
            FollowUp(
                lead_id=lead_id,
                assigned_to=assigned_to,
                type=payload.type,
                scheduled_at=payload.scheduled_at,
                notes=payload.notes,
            )
        )

    def get(self, follow_up_id: str) -> FollowUp | None:
        return self._repository.get_by_id(follow_up_id)

    def list_for_lead(
        self,
        lead_id: str,
        *,
        page: int,
        limit: int,
    ) -> tuple[list[FollowUp], int] | None:
        if not self._repository.lead_exists(lead_id):
            return None
        return self._repository.list_for_lead(
            lead_id,
            page=page,
            limit=limit,
        )

    def update(
        self,
        follow_up_id: str,
        payload: FollowUpPatch,
    ) -> FollowUp | None:
        follow_up = self._repository.get_by_id(follow_up_id)
        if follow_up is None:
            return None
        if follow_up.status != "PENDING":
            raise FollowUpTransitionError(
                "Only pending follow-ups can be updated"
            )

        updates = payload.model_dump(exclude_unset=True)
        if "assigned_to" in updates:
            assigned_to = updates["assigned_to"]
            if assigned_to is not None:
                assigned_to = str(assigned_to)
                if not self._repository.user_exists(assigned_to):
                    raise FollowUpAssigneeNotFoundError("Assigned user not found")
            updates["assigned_to"] = assigned_to

        updated = self._repository.update_pending(follow_up_id, updates)
        if updated is not None:
            return updated
        return self._raise_for_lost_transition(follow_up_id)

    def complete(self, follow_up_id: str) -> FollowUp | None:
        return self._transition(
            follow_up_id,
            status="COMPLETED",
            completed_at=utc_now(),
        )

    def cancel(self, follow_up_id: str) -> FollowUp | None:
        return self._transition(
            follow_up_id,
            status="CANCELLED",
            completed_at=None,
        )

    def _transition(
        self,
        follow_up_id: str,
        *,
        status: str,
        completed_at: datetime | None,
    ) -> FollowUp | None:
        follow_up = self._repository.get_by_id(follow_up_id)
        if follow_up is None:
            return None
        if follow_up.status != "PENDING":
            raise FollowUpTransitionError(
                f"Cannot change follow-up from {follow_up.status} to {status}"
            )

        updated = self._repository.transition_pending(
            follow_up_id,
            status=status,
            completed_at=completed_at,
        )
        if updated is not None:
            return updated
        return self._raise_for_lost_transition(follow_up_id)

    def _raise_for_lost_transition(self, follow_up_id: str) -> FollowUp | None:
        follow_up = self._repository.get_by_id(follow_up_id)
        if follow_up is None:
            return None
        raise FollowUpTransitionError(
            f"Cannot change follow-up from {follow_up.status}"
        )
