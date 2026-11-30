"""Pydantic schemas for conversations and messages."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


ConversationStatus = Literal["ACTIVE", "CLOSED"]
MessageDirection = Literal["INBOUND", "OUTBOUND"]
MessageSenderType = Literal["CUSTOMER", "BOT", "AGENT", "SYSTEM"]


class ConversationCreate(BaseModel):
    """Request body for creating a conversation."""

    model_config = ConfigDict(extra="forbid")

    lead_id: UUID
    channel: str = Field(min_length=1, max_length=30)
    external_conversation_id: str | None = Field(default=None, max_length=255)

    @field_validator("channel")
    @classmethod
    def validate_channel(cls, value: str) -> str:
        channel = value.strip()
        if not channel:
            raise ValueError("channel must not be blank")
        return channel

    @field_validator("external_conversation_id")
    @classmethod
    def validate_external_id(cls, value: str | None) -> str | None:
        if value is None:
            return None
        external_id = value.strip()
        if not external_id:
            raise ValueError("external_conversation_id must not be blank")
        return external_id


class ConversationRead(BaseModel):
    """Public conversation representation."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: str
    lead_id: str
    channel: str
    external_conversation_id: str | None
    status: ConversationStatus
    started_at: datetime
    ended_at: datetime | None
    created_at: datetime
    updated_at: datetime


class ConversationPage(BaseModel):
    """Paginated conversations for a lead."""

    model_config = ConfigDict(extra="forbid")

    items: list[ConversationRead]
    page: int
    limit: int
    total: int
    total_pages: int


class MessageCreate(BaseModel):
    """Request body for adding an inbound or outbound message."""

    model_config = ConfigDict(extra="forbid")

    sender_type: MessageSenderType
    direction: MessageDirection
    content: str = Field(min_length=1)
    external_message_id: str | None = Field(default=None, max_length=255)
    sender_user_id: UUID | None = None

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("content must not be blank")
        return value

    @field_validator("external_message_id")
    @classmethod
    def validate_external_id(cls, value: str | None) -> str | None:
        if value is None:
            return None
        external_id = value.strip()
        if not external_id:
            raise ValueError("external_message_id must not be blank")
        return external_id


class MessageRead(BaseModel):
    """Public message representation."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: str
    conversation_id: str
    sender_user_id: str | None
    sender_type: MessageSenderType
    direction: MessageDirection
    content: str
    external_message_id: str | None
    created_at: datetime


class MessagePage(BaseModel):
    """Paginated conversation messages."""

    model_config = ConfigDict(extra="forbid")

    items: list[MessageRead]
    page: int
    limit: int
    total: int
    total_pages: int
