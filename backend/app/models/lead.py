"""Lead model and current qualification state."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    CHAR,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base, UTCDateTime
from app.db.base import TimestampMixin, UUIDPrimaryKeyMixin


class Lead(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "leads"
    __table_args__ = (
        CheckConstraint(
            "score >= 0 AND score <= 100",
            name="ck_leads_score_range",
        ),
        CheckConstraint(
            "(classification = 'HOT' AND score >= 80) OR "
            "(classification = 'WARM' AND score >= 60 AND score <= 79) OR "
            "(classification = 'COLD' AND score <= 59)",
            name="ck_leads_classification_matches_score",
        ),
        CheckConstraint(
            "classification IN ('HOT', 'WARM', 'COLD')",
            name="ck_leads_classification",
        ),
        CheckConstraint(
            "transaction_type IS NULL OR transaction_type IN ('BUY', 'RENT', 'LEASE')",
            name="ck_leads_transaction_type",
        ),
        CheckConstraint(
            "property_type IS NULL OR property_type IN "
            "('APARTMENT', 'HOUSE', 'DUPLEX', 'TERRACE', 'DETACHED_HOUSE', "
            "'LAND', 'COMMERCIAL', 'OFFICE', 'OTHER', 'UNKNOWN')",
            name="ck_leads_property_type",
        ),
        CheckConstraint(
            "preferred_timeline IS NULL OR preferred_timeline IN "
            "('IMMEDIATE', 'WITHIN_1_MONTH', 'WITHIN_3_MONTHS', "
            "'WITHIN_6_MONTHS', 'RESEARCHING', 'UNKNOWN')",
            name="ck_leads_preferred_timeline",
        ),
        CheckConstraint(
            "status IN ('NEW', 'QUALIFYING', 'QUALIFIED', 'ASSIGNED', "
            "'CONTACTED', 'ENGAGED', 'VIEWING_SCHEDULED', 'NEGOTIATING', "
            "'NURTURE', 'CONVERTED', 'LOST')",
            name="ck_leads_status",
        ),
        CheckConstraint(
            "location_scope IS NULL OR location_scope IN ('SPECIFIC', 'GENERAL')",
            name="ck_leads_location_scope",
        ),
        CheckConstraint(
            "bedrooms IS NULL OR bedrooms >= 0",
            name="ck_leads_bedrooms_nonnegative",
        ),
        CheckConstraint(
            "property_size_sqm IS NULL OR property_size_sqm >= 0",
            name="ck_leads_property_size_nonnegative",
        ),
        CheckConstraint(
            "budget_min IS NULL OR budget_min >= 0",
            name="ck_leads_budget_min_nonnegative",
        ),
        CheckConstraint(
            "budget_max IS NULL OR budget_max >= 0",
            name="ck_leads_budget_max_nonnegative",
        ),
        CheckConstraint(
            "budget_min IS NULL OR budget_max IS NULL OR budget_min <= budget_max",
            name="ck_leads_budget_order",
        ),
        Index("ix_leads_created_at", "created_at"),
        Index("ix_leads_updated_at", "updated_at"),
    )

    name: Mapped[str | None] = mapped_column(String(150))
    email: Mapped[str | None] = mapped_column(String(254), index=True)
    phone: Mapped[str | None] = mapped_column(String(32), index=True)
    property_type: Mapped[str | None] = mapped_column(String(30))
    transaction_type: Mapped[str | None] = mapped_column(String(10))
    preferred_location: Mapped[str | None] = mapped_column(String(255), index=True)
    location_scope: Mapped[str | None] = mapped_column(String(12))
    bedrooms: Mapped[int | None] = mapped_column(Integer)
    property_size_sqm: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    budget_min: Mapped[Decimal | None] = mapped_column(Numeric(15, 2))
    budget_max: Mapped[Decimal | None] = mapped_column(Numeric(15, 2))
    budget_is_approximate: Mapped[bool | None] = mapped_column(Boolean)
    currency: Mapped[str | None] = mapped_column(CHAR(3))
    preferred_timeline: Mapped[str | None] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="NEW",
        index=True,
    )
    score: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
        index=True,
    )
    classification: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="COLD",
        server_default=text("'COLD'"),
        index=True,
    )
    lead_source: Mapped[str | None] = mapped_column(String(50), index=True)
    score_reason: Mapped[str | None] = mapped_column(Text)
    last_contacted_at: Mapped[datetime | None] = mapped_column(UTCDateTime())

    conversations: Mapped[list["Conversation"]] = relationship(
        back_populates="lead",
    )
    follow_ups: Mapped[list["FollowUp"]] = relationship(
        back_populates="lead",
    )
