from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest
from sqlalchemy import CheckConstraint, CHAR, UniqueConstraint, inspect
from sqlalchemy.dialects import mysql
from sqlalchemy.schema import CreateTable

from app.db import Base, UTCDateTime
from app.db.base import utc_now
from app.models import Conversation, FollowUp, Lead, Message, User


def test_only_approved_model_tables_are_registered():
    assert set(Base.metadata.tables) == {
        "leads",
        "conversations",
        "messages",
        "follow_ups",
        "users",
    }


def test_uuid_primary_keys_use_char_36_and_generate_valid_values():
    for model in (Lead, Conversation, Message, FollowUp, User):
        column = model.__table__.c.id
        assert isinstance(column.type, CHAR)
        assert column.type.length == 36
        assert UUID(column.default.arg(None)).version == 4


def test_model_relationships_and_foreign_keys():
    assert {relationship.key for relationship in inspect(Lead).relationships} == {
        "conversations",
        "follow_ups",
    }
    assert {relationship.key for relationship in inspect(Conversation).relationships} == {
        "lead",
        "messages",
    }
    assert {relationship.key for relationship in inspect(Message).relationships} == {
        "conversation",
        "sender",
    }
    assert {relationship.key for relationship in inspect(FollowUp).relationships} == {
        "lead",
        "assignee",
    }
    assert {relationship.key for relationship in inspect(User).relationships} == {
        "sent_messages",
        "follow_ups",
    }

    assert {fk.target_fullname for fk in Message.__table__.foreign_keys} == {
        "conversations.id",
        "users.id",
    }
    assert {fk.target_fullname for fk in FollowUp.__table__.foreign_keys} == {
        "leads.id",
        "users.id",
    }


def test_lead_score_defaults_and_constraints_match_classification_bands():
    score = Lead.__table__.c.score
    classification = Lead.__table__.c.classification
    assert score.default.arg == 0
    assert str(score.server_default.arg) == "0"
    assert classification.default.arg == "COLD"
    assert str(classification.server_default.arg) == "'COLD'"

    checks = {
        constraint.name: str(constraint.sqltext)
        for constraint in Lead.__table__.constraints
        if isinstance(constraint, CheckConstraint)
    }
    assert "ck_leads_score_range" in checks
    assert "ck_leads_classification_matches_score" in checks
    assert "ck_leads_transaction_type" in checks
    assert "'BUY', 'RENT', 'LEASE'" in checks["ck_leads_transaction_type"]
    assert "score >= 80" in checks["ck_leads_classification_matches_score"]
    assert "score >= 60 AND score <= 79" in checks[
        "ck_leads_classification_matches_score"
    ]
    assert "score <= 59" in checks["ck_leads_classification_matches_score"]


def test_messages_have_conversation_scoped_external_id_uniqueness():
    unique_constraints = {
        constraint.name: tuple(column.name for column in constraint.columns)
        for constraint in Message.__table__.constraints
        if isinstance(constraint, UniqueConstraint)
    }
    assert unique_constraints["uq_messages_conversation_external_message"] == (
        "conversation_id",
        "external_message_id",
    )


def test_important_lookup_columns_are_indexed():
    for column in ("status", "classification", "score", "email", "phone"):
        assert Lead.__table__.c[column].index
    lead_index_columns = {
        tuple(column.name for column in index.columns)
        for index in Lead.__table__.indexes
    }
    assert ("created_at",) in lead_index_columns
    assert ("updated_at",) in lead_index_columns
    assert Conversation.__table__.c.lead_id.index
    assert Message.__table__.c.conversation_id.index
    assert FollowUp.__table__.c.scheduled_at.index
    assert FollowUp.__table__.c.status.index


def test_mysql_ddl_compiles_without_creating_tables():
    for table in Base.metadata.sorted_tables:
        ddl = str(CreateTable(table).compile(dialect=mysql.dialect()))
        assert f"CREATE TABLE {table.name}" in ddl
        assert "CHAR(36)" in ddl


def test_utc_datetime_normalizes_to_utc_and_rejects_naive_values():
    utc_type = UTCDateTime()
    offset_value = datetime(
        2026,
        11,
        30,
        15,
        0,
        tzinfo=timezone(timedelta(hours=3)),
    )
    stored = utc_type.process_bind_param(offset_value, mysql.dialect())
    assert stored == datetime(2026, 11, 30, 12, 0)
    assert utc_type.process_result_value(stored, mysql.dialect()).utcoffset().total_seconds() == 0

    with pytest.raises(ValueError, match="timezone-aware"):
        utc_type.process_bind_param(datetime(2026, 11, 30, 12, 0), mysql.dialect())


def test_model_timestamp_defaults_are_utc_aware():
    for model in (Lead, Conversation, Message, FollowUp, User):
        created_at = model.__table__.c.created_at
        value = created_at.default.arg(None)
        assert value.tzinfo is not None
        assert value.utcoffset().total_seconds() == 0

    updated_at = Lead.__table__.c.updated_at
    assert updated_at.onupdate.arg(None).utcoffset().total_seconds() == 0
    assert utc_now().utcoffset().total_seconds() == 0
