"""Conversation and message management use cases."""

from app.models import Conversation, Message
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.message_repository import (
    DuplicateExternalMessageError,
    MessageRepository,
)
from app.schemas.conversation import ConversationCreate, MessageCreate


class MessageSenderNotFoundError(ValueError):
    """Raised when a message references a missing user."""


class ConversationManagementService:
    """Coordinate conversation and message validation and persistence."""

    def __init__(
        self,
        conversation_repository: ConversationRepository,
        message_repository: MessageRepository,
    ) -> None:
        self._conversations = conversation_repository
        self._messages = message_repository

    def create_conversation(
        self,
        payload: ConversationCreate,
    ) -> Conversation | None:
        lead_id = str(payload.lead_id)
        if not self._conversations.lead_exists(lead_id):
            return None
        return self._conversations.create(
            Conversation(
                lead_id=lead_id,
                channel=payload.channel,
                external_conversation_id=payload.external_conversation_id,
            )
        )

    def get_conversation(self, conversation_id: str) -> Conversation | None:
        return self._conversations.get_by_id(conversation_id)

    def list_for_lead(
        self,
        lead_id: str,
        *,
        page: int,
        limit: int,
    ) -> tuple[list[Conversation], int] | None:
        if not self._conversations.lead_exists(lead_id):
            return None
        return self._conversations.list_for_lead(
            lead_id,
            page=page,
            limit=limit,
        )

    def create_message(
        self,
        conversation_id: str,
        payload: MessageCreate,
    ) -> Message | None:
        if not self._messages.conversation_exists(conversation_id):
            return None

        sender_user_id = (
            str(payload.sender_user_id)
            if payload.sender_user_id is not None
            else None
        )
        if sender_user_id is not None and not self._messages.user_exists(
            sender_user_id
        ):
            raise MessageSenderNotFoundError("Message sender user not found")

        if (
            payload.external_message_id is not None
            and self._messages.get_by_external_id(
                conversation_id,
                payload.external_message_id,
            )
            is not None
        ):
            raise DuplicateExternalMessageError(
                "External message ID already exists in this conversation"
            )

        return self._messages.create(
            Message(
                conversation_id=conversation_id,
                sender_user_id=sender_user_id,
                sender_type=payload.sender_type,
                direction=payload.direction,
                content=payload.content,
                external_message_id=payload.external_message_id,
            )
        )

    def list_messages(
        self,
        conversation_id: str,
        *,
        page: int,
        limit: int,
    ) -> tuple[list[Message], int] | None:
        if not self._messages.conversation_exists(conversation_id):
            return None
        return self._messages.list_for_conversation(
            conversation_id,
            page=page,
            limit=limit,
        )
