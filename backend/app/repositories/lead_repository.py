"""Database operations for leads."""

from collections.abc import Mapping
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import Lead

_CLASSIFICATIONS = {"HOT", "WARM", "COLD"}
_TRANSACTION_TYPES = {"BUY", "RENT", "LEASE"}
_STATUSES = {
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
}
_SCORE_FIELDS = {"score", "classification", "score_reason"}
_IMMUTABLE_FIELDS = {"id", "created_at", "updated_at"}


class DuplicateLeadError(ValueError):
    """Raised when an existing lead identifier is reused."""


class LeadRepository:
    """Persist and query leads within a caller-managed SQLAlchemy session."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, lead: Lead) -> Lead:
        """Add and flush a lead without committing the caller's transaction."""
        if lead.id is not None:
            with self._session.no_autoflush:
                if self._session.get(Lead, lead.id) is not None:
                    raise DuplicateLeadError(f"Lead id already exists: {lead.id}")

        self._session.add(lead)
        self._session.flush()
        return lead

    def get_by_id(self, lead_id: str) -> Lead | None:
        return self._session.get(Lead, str(lead_id))

    def get_by_email(self, email: str | None) -> Lead | None:
        if not email or not email.strip():
            return None

        normalized_email = email.strip().lower()
        statement = (
            select(Lead)
            .where(func.lower(Lead.email) == normalized_email)
            .order_by(Lead.created_at.desc(), Lead.id.desc())
            .limit(1)
        )
        return self._session.scalars(statement).first()

    def get_by_phone(self, phone: str | None) -> Lead | None:
        if not phone or not phone.strip():
            return None

        statement = (
            select(Lead)
            .where(Lead.phone == phone.strip())
            .order_by(Lead.created_at.desc(), Lead.id.desc())
            .limit(1)
        )
        return self._session.scalars(statement).first()

    def list_leads(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        classification: str | None = None,
        transaction_type: str | None = None,
        status: str | None = None,
        search: str | None = None,
    ) -> tuple[list[Lead], int]:
        """Return a page of leads and the total matching count."""
        if page < 1:
            raise ValueError("page must be at least 1")
        if page_size < 1:
            raise ValueError("page_size must be at least 1")

        filters = []
        if classification is not None:
            normalized_classification = classification.strip().upper()
            if normalized_classification not in _CLASSIFICATIONS:
                raise ValueError("classification must be HOT, WARM, or COLD")
            filters.append(Lead.classification == normalized_classification)

        if transaction_type is not None:
            normalized_transaction_type = transaction_type.strip().upper()
            if normalized_transaction_type not in _TRANSACTION_TYPES:
                raise ValueError("transaction_type must be BUY, RENT, or LEASE")
            filters.append(Lead.transaction_type == normalized_transaction_type)

        if status is not None:
            normalized_status = status.strip().upper()
            if normalized_status not in _STATUSES:
                raise ValueError("status is not a supported lead status")
            filters.append(Lead.status == normalized_status)

        if search is not None and search.strip():
            escaped_search = (
                search.strip()
                .lower()
                .replace("\\", "\\\\")
                .replace("%", "\\%")
                .replace("_", "\\_")
            )
            search_pattern = f"%{escaped_search}%"
            filters.append(
                or_(
                    func.lower(Lead.name).like(search_pattern, escape="\\"),
                    func.lower(Lead.email).like(search_pattern, escape="\\"),
                    func.lower(Lead.phone).like(search_pattern, escape="\\"),
                    func.lower(Lead.preferred_location).like(
                        search_pattern,
                        escape="\\",
                    ),
                )
            )

        total_statement = select(func.count()).select_from(Lead).where(*filters)
        total = self._session.scalar(total_statement) or 0

        statement = (
            select(Lead)
            .where(*filters)
            .order_by(Lead.created_at.desc(), Lead.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(self._session.scalars(statement).all()), total

    def update(
        self,
        lead_id: str,
        updates: Mapping[str, Any],
    ) -> Lead | None:
        """Apply allowed lead detail changes; score fields use ``save_score``."""
        lead = self.get_by_id(lead_id)
        if lead is None:
            return None

        allowed_fields = {
            attribute.key
            for attribute in Lead.__mapper__.column_attrs
        } - _IMMUTABLE_FIELDS - _SCORE_FIELDS
        invalid_fields = set(updates) - allowed_fields
        if invalid_fields:
            raise ValueError(
                "Unsupported lead update field(s): "
                + ", ".join(sorted(invalid_fields))
            )

        for field, value in updates.items():
            setattr(lead, field, value)
        self._session.flush()
        return lead

    def save_score(
        self,
        lead_id: str,
        *,
        score: int,
        classification: str,
        score_reason: str,
    ) -> Lead | None:
        """Persist a scoring service result without recalculating it."""
        if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= 100:
            raise ValueError("score must be an integer from 0 to 100")

        normalized_classification = classification.strip().upper()
        if normalized_classification not in _CLASSIFICATIONS:
            raise ValueError("classification must be HOT, WARM, or COLD")
        if not isinstance(score_reason, str) or not score_reason.strip():
            raise ValueError("score_reason must be a non-empty string")

        lead = self.get_by_id(lead_id)
        if lead is None:
            return None

        lead.score = score
        lead.classification = normalized_classification
        lead.score_reason = score_reason
        self._session.flush()
        return lead
