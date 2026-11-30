"""Persisted inbound and outbound conversation messages."""

from datetime import datetime

from sqlalchemy import (
    CHAR,
    CheckConstraint,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base, UTCDateTime
from app.db.base import UUIDPrimaryKeyMixin, utc_now


class Message(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint(
            "sender_type IN ('CUSTOMER', 'BOT', 'AGENT', 'SYSTEM')",
            name="ck_messages_sender_type",
        ),
        CheckConstraint(
            "direction IN ('INBOUND', 'OUTBOUND')",
            name="ck_messages_direction",
        ),
        UniqueConstraint(
            "conversation_id",
            "external_message_id",
            name="uq_messages_conversation_external_message",
        ),
    )

    conversation_id: Mapped[str] = mapped_column(
        CHAR(36),
        ForeignKey("conversations.id"),
        nullable=False,
        index=True,
    )
    sender_user_id: Mapped[str | None] = mapped_column(
        CHAR(36),
        ForeignKey("users.id"),
        index=True,
    )
    sender_type: Mapped[str] = mapped_column(String(20), nullable=False)
    direction: Mapped[str] = mapped_column(String(10), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    external_message_id: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        index=True,
    )

    conversation: Mapped["Conversation"] = relationship(back_populates="messages")
    sender: Mapped["User | None"] = relationship(back_populates="sent_messages")
