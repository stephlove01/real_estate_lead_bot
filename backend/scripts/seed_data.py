"""Insert fictional, repeatable development records into the approved MVP tables."""

import argparse
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
import secrets
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.db.base import utc_now
from app.db.session import SessionLocal, engine
from app.models import Conversation, FollowUp, Lead, Message, User
from app.services.lead_scoring import score_lead


_SEED_NAMESPACE = uuid5(NAMESPACE_URL, "primehomes-realty/development-seed/v1")
_SEED_SOURCE = "development-seed"

_USERS = (
    ("admin", "Riley Hart", "riley.hart@primehomes.example.test", "ADMIN"),
    ("manager", "Morgan Vale", "morgan.vale@primehomes.example.test", "MANAGER"),
    ("sales-agent", "Jordan Lane", "jordan.lane@primehomes.example.test", "SALES_AGENT"),
)

_LEAD_DATA = (
    (
        "hot-buyer",
        {
            "name": "Avery Demo",
            "email": "avery.demo@customer.example.test",
            "property_type": "APARTMENT",
            "transaction_type": "BUY",
            "preferred_location": "Lekki Phase 1, Lagos",
            "location_scope": "SPECIFIC",
            "bedrooms": 3,
            "property_size_sqm": Decimal("120.00"),
            "budget_min": Decimal("70000000.00"),
            "budget_max": Decimal("80000000.00"),
            "budget_is_approximate": False,
            "currency": "NGN",
            "preferred_timeline": "IMMEDIATE",
            "status": "QUALIFIED",
            "lead_source": _SEED_SOURCE,
        },
    ),
    (
        "warm-renter",
        {
            "name": "Sam Sample",
            "email": "sam.sample@customer.example.test",
            "property_type": "APARTMENT",
            "transaction_type": "RENT",
            "preferred_location": "Ikeja, Lagos",
            "location_scope": "GENERAL",
            "bedrooms": 2,
            "budget_min": Decimal("1500000.00"),
            "budget_max": Decimal("2500000.00"),
            "budget_is_approximate": True,
            "currency": "NGN",
            "preferred_timeline": "WITHIN_3_MONTHS",
            "status": "ENGAGED",
            "lead_source": _SEED_SOURCE,
        },
    ),
    (
        "cold-lease",
        {
            "name": "Casey Example",
            "email": "casey.example@customer.example.test",
            "property_type": "COMMERCIAL",
            "transaction_type": "LEASE",
            "preferred_location": "Wuse II, Abuja",
            "location_scope": "GENERAL",
            "budget_max": Decimal("50000000.00"),
            "budget_is_approximate": True,
            "currency": "NGN",
            "preferred_timeline": "RESEARCHING",
            "status": "NURTURE",
            "lead_source": _SEED_SOURCE,
        },
    ),
)


@dataclass(frozen=True)
class SeedSummary:
    users: int = 0
    leads: int = 0
    conversations: int = 0
    messages: int = 0
    follow_ups: int = 0

    @property
    def total(self) -> int:
        return (
            self.users
            + self.leads
            + self.conversations
            + self.messages
            + self.follow_ups
        )


def _seed_id(entity: str, key: str) -> str:
    return str(uuid5(_SEED_NAMESPACE, f"{entity}:{key}"))


def _insert_users(session: Session, now: datetime) -> int:
    inserted = 0
    for key, name, email, role in _USERS:
        user_id = _seed_id("user", key)
        if session.get(User, user_id) is not None:
            continue
        if session.scalar(select(User.id).where(User.email == email).limit(1)):
            raise ValueError(
                "A development seed user conflicts with existing user data; "
                "the transaction was rolled back."
            )
        session.add(
            User(
                id=user_id,
                name=name,
                email=email,
                password_hash=hash_password(secrets.token_urlsafe(32)),
                role=role,
                account_status="INACTIVE",
                created_at=now,
                updated_at=now,
            )
        )
        inserted += 1
    session.flush()
    return inserted


def _insert_leads(session: Session, now: datetime) -> int:
    inserted = 0
    for key, values in _LEAD_DATA:
        lead = Lead(
            id=_seed_id("lead", key),
            created_at=now,
            updated_at=now,
            **values,
        )
        lead.last_contacted_at = (
            now - timedelta(hours=2) if key == "hot-buyer" else None
        )
        score_lead(lead)

        if session.get(Lead, lead.id) is not None:
            continue
        if session.scalar(select(Lead.id).where(Lead.email == lead.email).limit(1)):
            raise ValueError(
                "A development seed lead conflicts with existing lead data; "
                "the transaction was rolled back."
            )
        session.add(lead)
        inserted += 1
    session.flush()
    return inserted


def _insert_conversations(session: Session, now: datetime) -> int:
    records = (
        ("hot", "hot-buyer", "WHATSAPP", "ACTIVE", 3, None),
        ("warm", "warm-renter", "WEB", "CLOSED", 5, 1),
        ("cold", "cold-lease", "EMAIL", "ACTIVE", 2, None),
    )
    inserted = 0
    for key, lead_key, channel, status, started_days_ago, ended_days_ago in records:
        conversation_id = _seed_id("conversation", key)
        external_id = f"development-seed-conversation-{key}"
        if session.get(Conversation, conversation_id) is not None:
            continue
        if session.scalar(
            select(Conversation.id)
            .where(Conversation.external_conversation_id == external_id)
            .limit(1)
        ):
            raise ValueError(
                "A development seed conversation conflicts with existing data; "
                "the transaction was rolled back."
            )
        session.add(
            Conversation(
                id=conversation_id,
                lead_id=_seed_id("lead", lead_key),
                channel=channel,
                external_conversation_id=external_id,
                status=status,
                started_at=now - timedelta(days=started_days_ago),
                ended_at=(
                    now - timedelta(days=ended_days_ago)
                    if ended_days_ago is not None
                    else None
                ),
                created_at=now,
                updated_at=now,
            )
        )
        inserted += 1
    session.flush()
    return inserted


def _insert_messages(session: Session, now: datetime) -> int:
    records = (
        (
            "hot-inbound",
            "hot",
            "CUSTOMER",
            "INBOUND",
            "I am looking to buy a three-bedroom apartment.",
            None,
            90,
        ),
        (
            "hot-outbound",
            "hot",
            "AGENT",
            "OUTBOUND",
            "This is a fictional development enquiry response.",
            "sales-agent",
            80,
        ),
        (
            "warm-inbound",
            "warm",
            "CUSTOMER",
            "INBOUND",
            "I am exploring a two-bedroom rental.",
            None,
            3 * 24 * 60 * 60 + 120,
        ),
        (
            "warm-outbound",
            "warm",
            "BOT",
            "OUTBOUND",
            "This is a fictional automated response.",
            None,
            3 * 24 * 60 * 60 + 110,
        ),
        (
            "cold-inbound",
            "cold",
            "CUSTOMER",
            "INBOUND",
            "I am researching a commercial lease.",
            None,
            180,
        ),
        (
            "cold-outbound",
            "cold",
            "BOT",
            "OUTBOUND",
            "This is a fictional development follow-up.",
            None,
            170,
        ),
    )
    inserted = 0
    for (
        key,
        conversation_key,
        sender_type,
        direction,
        content,
        sender_key,
        seconds_ago,
    ) in records:
        message_id = _seed_id("message", key)
        conversation_id = _seed_id("conversation", conversation_key)
        external_id = f"development-seed-message-{key}"
        if session.get(Message, message_id) is not None:
            continue
        if session.scalar(
            select(Message.id)
            .where(
                Message.conversation_id == conversation_id,
                Message.external_message_id == external_id,
            )
            .limit(1)
        ):
            raise ValueError(
                "A development seed message conflicts with existing data; "
                "the transaction was rolled back."
            )
        session.add(
            Message(
                id=message_id,
                conversation_id=conversation_id,
                sender_user_id=(
                    _seed_id("user", sender_key) if sender_key is not None else None
                ),
                sender_type=sender_type,
                direction=direction,
                content=content,
                external_message_id=external_id,
                created_at=now - timedelta(seconds=seconds_ago),
            )
        )
        inserted += 1
    session.flush()
    return inserted


def _insert_follow_ups(session: Session, now: datetime) -> int:
    records = (
        ("hot-viewing", "hot-buyer", "sales-agent", "PROPERTY_VIEWING", 2),
        ("warm-call", "warm-renter", "sales-agent", "CALL", 1),
        ("cold-email", "cold-lease", "manager", "EMAIL", 5),
    )
    inserted = 0
    for key, lead_key, user_key, follow_up_type, days_ahead in records:
        follow_up_id = _seed_id("follow-up", key)
        if session.get(FollowUp, follow_up_id) is not None:
            continue
        session.add(
            FollowUp(
                id=follow_up_id,
                lead_id=_seed_id("lead", lead_key),
                assigned_to=_seed_id("user", user_key),
                type=follow_up_type,
                scheduled_at=now + timedelta(days=days_ahead),
                status="PENDING",
                notes="Fictional development seed follow-up.",
                created_at=now,
                updated_at=now,
            )
        )
        inserted += 1
    session.flush()
    return inserted


def seed_development_data(
    session_factory: Callable[[], Session] = SessionLocal,
) -> SeedSummary:
    """Insert missing sample rows in one transaction without updating existing rows."""
    with session_factory() as session:
        with session.begin():
            now = utc_now()
            return SeedSummary(
                users=_insert_users(session, now),
                leads=_insert_leads(session, now),
                conversations=_insert_conversations(session, now),
                messages=_insert_messages(session, now),
                follow_ups=_insert_follow_ups(session, now),
            )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="insert seed rows; without this option, no database connection is made",
    )
    args = parser.parse_args(argv)
    if not args.apply:
        print("No changes made. Pass --apply to explicitly insert development seed rows.")
        return 0
    if settings.app_env.strip().lower() != "development":
        parser.error("seed data may only be applied when APP_ENV=development")
    if engine.dialect.name != "mysql" or engine.url.database != "real_estate_leads":
        parser.error(
            "seed data requires the configured MySQL database real_estate_leads"
        )

    summary = seed_development_data()
    print(
        "Development seed complete: "
        f"inserted {summary.total} rows "
        f"(users={summary.users}, leads={summary.leads}, "
        f"conversations={summary.conversations}, messages={summary.messages}, "
        f"follow_ups={summary.follow_ups})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
