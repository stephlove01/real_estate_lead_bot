"""Database operations for conversation messages."""

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Conversation, Message, User


class DuplicateExternalMessageError(ValueError):
    """Raised when an external message ID is reused in one conversation."""


class MessageRepository:
    """Persist and query messages within a caller-managed session."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def conversation_exists(self, conversation_id: str) -> bool:
        return self._session.get(Conversation, conversation_id) is not None

    def user_exists(self, user_id: str) -> bool:
        return self._session.get(User, user_id) is not None

    def get_by_external_id(
        self,
        conversation_id: str,
        external_message_id: str,
    ) -> Message | None:
        statement = select(Message).where(
            Message.conversation_id == conversation_id,
            Message.external_message_id == external_message_id,
        )
        return self._session.scalars(statement).first()

    def create(self, message: Message) -> Message:
        self._session.add(message)
        try:
            self._session.flush()
        except IntegrityError as exc:
            self._session.rollback()
            if (
                message.external_message_id is not None
                and self.get_by_external_id(
                    message.conversation_id,
                    message.external_message_id,
                )
                is not None
            ):
                raise DuplicateExternalMessageError(
                    "External message ID already exists in this conversation"
                ) from exc
            raise
        return message

    def list_for_conversation(
        self,
        conversation_id: str,
        *,
        page: int,
        limit: int,
    ) -> tuple[list[Message], int]:
        total = self._session.scalar(
            select(func.count())
            .select_from(Message)
            .where(Message.conversation_id == conversation_id)
        ) or 0
        statement = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc(), Message.id.asc())
            .offset((page - 1) * limit)
            .limit(limit)
        )
        return list(self._session.scalars(statement).all()), total
