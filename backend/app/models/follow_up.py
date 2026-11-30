"""Lead follow-up model."""

from datetime import datetime

from sqlalchemy import CHAR, CheckConstraint, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base, UTCDateTime
from app.db.base import TimestampMixin, UUIDPrimaryKeyMixin


class FollowUp(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "follow_ups"
    __table_args__ = (
        CheckConstraint(
            "type IN ('CALL', 'EMAIL', 'WHATSAPP', 'MEETING', "
            "'PROPERTY_VIEWING', 'OTHER')",
            name="ck_follow_ups_type",
        ),
        CheckConstraint(
            "status IN ('PENDING', 'COMPLETED', 'CANCELLED')",
            name="ck_follow_ups_status",
        ),
    )

    lead_id: Mapped[str] = mapped_column(
        CHAR(36),
        ForeignKey("leads.id"),
        nullable=False,
        index=True,
    )
    assigned_to: Mapped[str | None] = mapped_column(
        CHAR(36),
        ForeignKey("users.id"),
        index=True,
    )
    type: Mapped[str] = mapped_column(String(30), nullable=False)
    scheduled_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        index=True,
    )
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="PENDING",
        index=True,
    )
    notes: Mapped[str | None] = mapped_column(Text)

    lead: Mapped["Lead"] = relationship(back_populates="follow_ups")
    assignee: Mapped["User | None"] = relationship(back_populates="follow_ups")
