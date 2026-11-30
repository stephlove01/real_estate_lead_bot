from uuid import UUID

import pytest
from sqlalchemy import create_engine, func, inspect, select
from sqlalchemy.orm import Session, sessionmaker

from app.db import Base
from app.models import Conversation, FollowUp, Lead, Message, User
from scripts import seed_data


APPROVED_TABLES = {
    "leads",
    "conversations",
    "messages",
    "follow_ups",
    "users",
}


@pytest.fixture
def sqlite_database():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    try:
        yield engine, factory
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_seed_data_is_idempotent_and_preserves_existing_rows(sqlite_database):
    engine, session_factory = sqlite_database

    first = seed_data.seed_development_data(session_factory)
    assert first.users == 3
    assert first.leads == 3
    assert first.conversations == 3
    assert first.messages == 6
    assert first.follow_ups == 3

    with Session(engine) as session:
        seeded_lead = session.get(Lead, seed_data._seed_id("lead", "hot-buyer"))
        seeded_user = session.get(User, seed_data._seed_id("user", "admin"))
        assert seeded_lead is not None
        assert seeded_user is not None
        seeded_lead.name = "Locally edited fictional lead"
        seeded_user.name = "Locally edited fictional user"
        session.commit()

    second = seed_data.seed_development_data(session_factory)
    assert second.total == 0

    with Session(engine) as session:
        leads = session.scalars(select(Lead)).all()
        users = session.scalars(select(User)).all()
        conversations = session.scalars(select(Conversation)).all()
        messages = session.scalars(select(Message)).all()
        follow_ups = session.scalars(select(FollowUp)).all()

        assert len(leads) == 3
        assert len(users) == 3
        assert len(conversations) == 3
        assert len(messages) == 6
        assert len(follow_ups) == 3
        assert {
            (lead.transaction_type, lead.classification)
            for lead in leads
        } == {("BUY", "HOT"), ("RENT", "WARM"), ("LEASE", "COLD")}
        assert len({lead.budget_max for lead in leads}) == 3
        assert len({lead.preferred_location for lead in leads}) == 3
        assert {
            (lead.property_type, lead.bedrooms)
            for lead in leads
        } == {("APARTMENT", 3), ("APARTMENT", 2), ("COMMERCIAL", None)}
        assert {lead.preferred_timeline for lead in leads} == {
            "IMMEDIATE",
            "WITHIN_3_MONTHS",
            "RESEARCHING",
        }
        assert {message.direction for message in messages} == {"INBOUND", "OUTBOUND"}
        assert {message.sender_type for message in messages} >= {
            "CUSTOMER",
            "BOT",
            "AGENT",
        }
        assert all(lead.email.endswith(".test") for lead in leads)
        assert all(user.account_status == "INACTIVE" for user in users)
        assert all(
            user.password_hash.startswith(("$2a$", "$2b$", "$2y$"))
            for user in users
        )
        lead_ids = {lead.id for lead in leads}
        user_ids = {user.id for user in users}
        conversation_ids = {conversation.id for conversation in conversations}
        assert {conversation.lead_id for conversation in conversations} == lead_ids
        assert {message.conversation_id for message in messages} == conversation_ids
        assert {follow_up.lead_id for follow_up in follow_ups} == lead_ids
        assert {
            follow_up.assigned_to for follow_up in follow_ups
        } <= user_ids
        assert {
            follow_up.type for follow_up in follow_ups
        } == {"PROPERTY_VIEWING", "CALL", "EMAIL"}
        assert session.get(
            Lead, seed_data._seed_id("lead", "hot-buyer")
        ).name == "Locally edited fictional lead"
        assert session.get(
            User, seed_data._seed_id("user", "admin")
        ).name == "Locally edited fictional user"

    assert set(inspect(engine).get_table_names()) == APPROVED_TABLES


def test_seed_data_uses_valid_deterministic_uuids_and_utc_timestamps(sqlite_database):
    engine, session_factory = sqlite_database
    seed_data.seed_development_data(session_factory)

    with Session(engine) as session:
        for model in (User, Lead, Conversation, Message, FollowUp):
            records = session.scalars(select(model)).all()
            assert records
            for record in records:
                assert UUID(record.id).version == 5
                for field in (
                    "created_at",
                    "updated_at",
                    "started_at",
                    "ended_at",
                    "scheduled_at",
                    "last_contacted_at",
                ):
                    timestamp = getattr(record, field, None)
                    if timestamp is not None:
                        assert timestamp.tzinfo is not None
                        assert timestamp.utcoffset().total_seconds() == 0


def test_seed_data_rolls_back_flushed_rows_on_failure(sqlite_database):
    engine, _ = sqlite_database

    class FailAfterFlushSession(Session):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.fail_after_flush = True

        def flush(self, objects=None):
            super().flush(objects)
            if self.fail_after_flush:
                self.fail_after_flush = False
                raise RuntimeError("injected seed failure")

    failing_factory = sessionmaker(
        bind=engine,
        class_=FailAfterFlushSession,
        expire_on_commit=False,
    )
    with pytest.raises(RuntimeError, match="injected seed failure"):
        seed_data.seed_development_data(failing_factory)

    with Session(engine) as session:
        for model in (User, Lead, Conversation, Message, FollowUp):
            assert session.scalar(select(func.count()).select_from(model)) == 0


def test_cli_without_apply_does_not_run_seed(monkeypatch, capsys):
    def unexpected_seed():
        pytest.fail("the CLI must not invoke the seed operation without --apply")

    monkeypatch.setattr(seed_data, "seed_development_data", unexpected_seed)

    assert seed_data.main([]) == 0
    assert "No changes made" in capsys.readouterr().out


def test_cli_refuses_seed_outside_development(monkeypatch):
    monkeypatch.setattr(seed_data.settings, "app_env", "production")

    with pytest.raises(SystemExit) as exc_info:
        seed_data.main(["--apply"])

    assert exc_info.value.code == 2
