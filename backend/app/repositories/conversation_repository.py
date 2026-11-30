"""Database operations for conversations."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Conversation, Lead


class ConversationRepository:
    """Persist and query conversations within a caller-managed session."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def lead_exists(self, lead_id: str) -> bool:
        return self._session.get(Lead, lead_id) is not None

    def create(self, conversation: Conversation) -> Conversation:
        self._session.add(conversation)
        self._session.flush()
        return conversation

    def get_by_id(self, conversation_id: str) -> Conversation | None:
        return self._session.get(Conversation, conversation_id)

    def list_for_lead(
        self,
        lead_id: str,
        *,
        page: int,
        limit: int,
    ) -> tuple[list[Conversation], int]:
        total = self._session.scalar(
            select(func.count())
            .select_from(Conversation)
            .where(Conversation.lead_id == lead_id)
        ) or 0
        statement = (
            select(Conversation)
            .where(Conversation.lead_id == lead_id)
            .order_by(Conversation.created_at.desc(), Conversation.id.desc())
            .offset((page - 1) * limit)
            .limit(limit)
        )
        return list(self._session.scalars(statement).all()), total
