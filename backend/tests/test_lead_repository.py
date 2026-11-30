from decimal import Decimal

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import Base
from app.models import Lead
from app.repositories.lead_repository import DuplicateLeadError, LeadRepository
from app.services.lead_scoring import score_lead


@pytest.fixture
def sqlite_engine():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    try:
        yield engine
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture
def db_session(sqlite_engine):
    with Session(sqlite_engine, expire_on_commit=False) as session:
        yield session
        session.rollback()


@pytest.fixture
def repository(db_session):
    return LeadRepository(db_session)


def test_create_and_retrieve_lead_by_id(repository):
    lead = repository.create(Lead(name="Ada Lovelace"))

    assert lead.id is not None
    assert repository.get_by_id(lead.id) is lead


def test_created_lead_is_visible_after_caller_commits(sqlite_engine, db_session):
    repository = LeadRepository(db_session)
    lead = repository.create(Lead(name="Committed through repository"))
    db_session.commit()

    with Session(sqlite_engine) as verification_session:
        persisted = verification_session.get(Lead, lead.id)

    assert persisted is not None
    assert persisted.name == "Committed through repository"


def test_retrieve_lead_by_email_and_phone(repository):
    lead = repository.create(
        Lead(
            name="Ada Lovelace",
            email="ada@example.com",
            phone="+2348000000000",
        )
    )

    assert repository.get_by_email(" ADA@example.com ") is lead
    assert repository.get_by_phone(" +2348000000000 ") is lead
    assert repository.get_by_email(" ") is None
    assert repository.get_by_phone(None) is None


def test_update_lead_details(repository):
    lead = repository.create(Lead(name="Ada"))

    updated = repository.update(
        lead.id,
        {"name": "Ada Lovelace", "preferred_location": "Lekki"},
    )

    assert updated is lead
    assert updated.name == "Ada Lovelace"
    assert updated.preferred_location == "Lekki"


def test_score_service_result_is_persisted_without_repository_recalculation(
    repository,
    db_session,
):
    lead = repository.create(
        Lead(
            name="Ada",
            transaction_type="BUY",
            property_type="APARTMENT",
            preferred_location="Lekki",
            location_scope="SPECIFIC",
            budget_max=Decimal("80000000"),
            budget_is_approximate=False,
            preferred_timeline="IMMEDIATE",
            phone="+2348000000000",
        )
    )
    result = score_lead(lead)

    persisted = repository.save_score(
        lead.id,
        score=result.score,
        classification=result.classification,
        score_reason=result.reason,
    )

    assert persisted is lead
    assert (persisted.score, persisted.classification, persisted.score_reason) == (
        result.score,
        result.classification,
        result.reason,
    )
    db_session.commit()
    with Session(db_session.bind) as verification_session:
        persisted_again = verification_session.get(Lead, lead.id)
    assert persisted_again is not None
    assert persisted_again.score == result.score
    assert persisted_again.classification == result.classification
    assert persisted_again.score_reason == result.reason


@pytest.mark.parametrize(
    ("score", "classification"),
    [(85, "HOT"), (65, "WARM"), (20, "COLD")],
)
def test_filter_by_classification(repository, score, classification):
    lead = repository.create(Lead(name=classification))
    repository.save_score(
        lead.id,
        score=score,
        classification=classification,
        score_reason="test score",
    )

    results, total = repository.list_leads(classification=classification.lower())

    assert total == 1
    assert results == [lead]


def test_filter_by_status(repository):
    new_lead = repository.create(Lead(name="New lead"))
    contacted_lead = repository.create(Lead(name="Contacted lead"))
    repository.update(contacted_lead.id, {"status": "CONTACTED"})

    results, total = repository.list_leads(status="contacted")

    assert total == 1
    assert results == [contacted_lead]
    assert results[0] is not new_lead


def test_pagination_returns_requested_page_and_matching_total(repository):
    leads = [repository.create(Lead(name=f"Lead {number}")) for number in range(5)]

    first_page, total = repository.list_leads(page=1, page_size=2)
    second_page, second_total = repository.list_leads(page=2, page_size=2)
    last_page, last_total = repository.list_leads(page=3, page_size=2)

    assert len(first_page) == 2
    assert len(second_page) == 2
    assert len(last_page) == 1
    assert total == second_total == last_total == 5
    assert {
        lead.id for lead in first_page + second_page + last_page
    } == {lead.id for lead in leads}


def test_missing_lead_is_handled_without_error(repository):
    assert repository.get_by_id("missing-id") is None
    assert repository.update("missing-id", {"name": "New name"}) is None
    assert repository.save_score(
        "missing-id",
        score=0,
        classification="COLD",
        score_reason="No data",
    ) is None


def test_duplicate_explicit_lead_id_is_rejected(repository):
    lead = repository.create(Lead(id="00000000-0000-4000-8000-000000000001"))

    with pytest.raises(DuplicateLeadError):
        repository.create(Lead(id=lead.id))


@pytest.mark.parametrize(
    ("page", "page_size"),
    [(0, 10), (1, 0), (-1, 10)],
)
def test_invalid_pagination_is_rejected(repository, page, page_size):
    with pytest.raises(ValueError):
        repository.list_leads(page=page, page_size=page_size)


def test_update_rejects_score_fields_and_unknown_fields(repository):
    lead = repository.create(Lead(name="Ada"))

    with pytest.raises(ValueError, match="score"):
        repository.update(lead.id, {"score": 90})
    with pytest.raises(ValueError, match="unknown_field"):
        repository.update(lead.id, {"unknown_field": "value"})


def test_save_score_rejects_invalid_score_and_database_rejects_mismatched_classification(
    repository,
):
    lead = repository.create(Lead(name="Ada"))

    with pytest.raises(ValueError, match="integer from 0 to 100"):
        repository.save_score(
            lead.id,
            score=101,
            classification="HOT",
            score_reason="invalid",
        )
    with pytest.raises(IntegrityError):
        repository.save_score(
            lead.id,
            score=60,
            classification="COLD",
            score_reason="invalid",
        )


def test_create_does_not_commit_before_caller_transaction(db_session, repository):
    lead = repository.create(Lead(name="Uncommitted lead"))
    assert db_session.in_transaction()
    assert db_session.scalar(select(Lead).where(Lead.id == lead.id)) is lead
