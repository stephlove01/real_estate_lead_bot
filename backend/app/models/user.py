"""Internal staff account model."""

from datetime import datetime

from sqlalchemy import CHAR, CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base, UTCDateTime
from app.db.base import TimestampMixin, UUIDPrimaryKeyMixin


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "role IN ('ADMIN', 'MANAGER', 'SALES_AGENT')",
            name="ck_users_role",
        ),
        CheckConstraint(
            "account_status IN ('ACTIVE', 'INACTIVE')",
            name="ck_users_account_status",
        ),
    )

    name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(
        String(254),
        nullable=False,
        unique=True,
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    account_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="ACTIVE",
        index=True,
    )
    last_login_at: Mapped[datetime | None] = mapped_column(UTCDateTime())

    sent_messages: Mapped[list["Message"]] = relationship(
        back_populates="sender",
    )
    follow_ups: Mapped[list["FollowUp"]] = relationship(
        back_populates="assignee",
    )
