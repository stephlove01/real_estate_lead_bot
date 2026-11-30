"""Database operations for lead follow-ups."""

from collections.abc import Mapping
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.db.base import utc_now
from app.models import FollowUp, Lead, User


_UPDATABLE_FIELDS = {"type", "scheduled_at", "assigned_to", "notes"}


class FollowUpRepository:
    """Persist and query follow-ups within a caller-managed session."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def lead_exists(self, lead_id: str) -> bool:
        return self._session.get(Lead, lead_id) is not None

    def user_exists(self, user_id: str) -> bool:
        return self._session.get(User, user_id) is not None

    def create(self, follow_up: FollowUp) -> FollowUp:
        self._session.add(follow_up)
        self._session.flush()
        return follow_up

    def get_by_id(self, follow_up_id: str) -> FollowUp | None:
        return self._session.get(FollowUp, follow_up_id)

    def list_for_lead(
        self,
        lead_id: str,
        *,
        page: int,
        limit: int,
    ) -> tuple[list[FollowUp], int]:
        total = self._session.scalar(
            select(func.count())
            .select_from(FollowUp)
            .where(FollowUp.lead_id == lead_id)
        ) or 0
        statement = (
            select(FollowUp)
            .where(FollowUp.lead_id == lead_id)
            .order_by(FollowUp.scheduled_at.asc(), FollowUp.id.asc())
            .offset((page - 1) * limit)
            .limit(limit)
        )
        return list(self._session.scalars(statement).all()), total

    def update_pending(
        self,
        follow_up_id: str,
        updates: Mapping[str, object],
    ) -> FollowUp | None:
        invalid_fields = set(updates) - _UPDATABLE_FIELDS
        if invalid_fields:
            raise ValueError(
                "Unsupported follow-up update field(s): "
                + ", ".join(sorted(invalid_fields))
            )
        statement = (
            update(FollowUp)
            .where(
                FollowUp.id == follow_up_id,
                FollowUp.status == "PENDING",
            )
            .values(**updates, updated_at=utc_now())
            .execution_options(synchronize_session="fetch")
        )
        result = self._session.execute(statement)
        if result.rowcount != 1:
            return None
        self._session.flush()
        return self._refresh(follow_up_id)

    def transition_pending(
        self,
        follow_up_id: str,
        *,
        status: str,
        completed_at: datetime | None = None,
    ) -> FollowUp | None:
        statement = (
            update(FollowUp)
            .where(
                FollowUp.id == follow_up_id,
                FollowUp.status == "PENDING",
            )
            .values(
                status=status,
                completed_at=completed_at,
                updated_at=utc_now(),
            )
            .execution_options(synchronize_session="fetch")
        )
        result = self._session.execute(statement)
        if result.rowcount != 1:
            return None
        self._session.flush()
        return self._refresh(follow_up_id)

    def _refresh(self, follow_up_id: str) -> FollowUp:
        statement = (
            select(FollowUp)
            .where(FollowUp.id == follow_up_id)
            .execution_options(populate_existing=True)
        )
        follow_up = self._session.scalars(statement).one()
        return follow_up
