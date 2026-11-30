from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import pytest

from app.db import Base
from app.db.session import get_db
from app.main import app


@pytest.fixture
def api_client():
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False,
    )

    def override_get_db():
        with session_factory() as session:
            try:
                yield session
                session.commit()
            except BaseException:
                session.rollback()
                raise

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()


def lead_payload(**overrides):
    payload = {
        "name": "Avery Example",
        "email": "avery@example.test",
        "phone": "+234800005588",
        "property_type": "APARTMENT",
        "transaction_type": "BUY",
        "location": "Lekki",
        "location_scope": "SPECIFIC",
        "bedrooms": 3,
        "budget_min": 70000000,
        "budget_max": 80000000,
        "budget_is_approximate": False,
        "currency": "NGN",
        "timeline": "IMMEDIATE",
        "source": "WEBSITE",
    }
    payload.update(overrides)
    return payload


def test_create_lead_scores_and_returns_api_field_aliases(api_client):
    response = api_client.post("/api/v1/leads", json=lead_payload())

    assert response.status_code == 201
    lead = response.json()
    assert lead["id"]
    assert lead["location"] == "Lekki"
    assert lead["timeline"] == "IMMEDIATE"
    assert lead["source"] == "WEBSITE"
    assert lead["score"] == 100
    assert lead["classification"] == "HOT"
    assert "score_reason" in lead


def test_list_leads_paginates_and_filters_by_classification_and_transaction_type(
    api_client,
):
    api_client.post("/api/v1/leads", json=lead_payload())
    api_client.post(
        "/api/v1/leads",
        json=lead_payload(
            name="Robin Renter",
            email="robin@example.test",
            phone=None,
            transaction_type="RENT",
            location="Ikeja",
            location_scope="GENERAL",
            bedrooms=2,
            budget_min=1500000,
            budget_max=2500000,
            budget_is_approximate=True,
            timeline="WITHIN_3_MONTHS",
        ),
    )
    api_client.post(
        "/api/v1/leads",
        json=lead_payload(
            name="Casey Researcher",
            email="casey@example.test",
            phone=None,
            property_type="UNKNOWN",
            transaction_type="LEASE",
            location="Wuse II",
            location_scope=None,
            bedrooms=None,
            budget_min=None,
            budget_max=None,
            budget_is_approximate=None,
            timeline=None,
        ),
    )

    paged = api_client.get("/api/v1/leads", params={"page": 1, "limit": 2})
    assert paged.status_code == 200
    assert len(paged.json()["items"]) == 2
    assert paged.json()["total"] == 3
    assert paged.json()["total_pages"] == 2

    warm = api_client.get(
        "/api/v1/leads",
        params={"classification": "WARM"},
    ).json()
    assert warm["total"] == 1
    assert warm["items"][0]["transaction_type"] == "RENT"

    lease = api_client.get(
        "/api/v1/leads",
        params={"transaction_type": "LEASE"},
    ).json()
    assert lease["total"] == 1
    assert lease["items"][0]["classification"] == "COLD"


@pytest.mark.parametrize(
    "search_term",
    ["Avery Example", "avery@example.test", "234800005588", "Lekki"],
)
def test_list_search_matches_name_email_phone_and_location(api_client, search_term):
    created = api_client.post("/api/v1/leads", json=lead_payload()).json()

    response = api_client.get(
        "/api/v1/leads",
        params={"search": search_term},
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["id"] == created["id"]


def test_get_existing_and_unknown_lead(api_client):
    created = api_client.post("/api/v1/leads", json=lead_payload()).json()

    found = api_client.get(f"/api/v1/leads/{created['id']}")
    missing = api_client.get(
        "/api/v1/leads/00000000-0000-4000-8000-000000000001"
    )

    assert found.status_code == 200
    assert found.json()["id"] == created["id"]
    assert missing.status_code == 404


def test_invalid_lead_uuids_return_validation_errors(api_client):
    invalid_get = api_client.get("/api/v1/leads/not-a-uuid")
    invalid_patch = api_client.patch(
        "/api/v1/leads/not-a-uuid",
        json={"name": "Updated"},
    )

    assert invalid_get.status_code == 422
    assert invalid_patch.status_code == 422


def test_patch_recalculates_score_and_preserves_omitted_fields(api_client):
    created = api_client.post(
        "/api/v1/leads",
        json=lead_payload(
            name="Taylor Partial",
            email="taylor@example.test",
            phone=None,
            property_type="UNKNOWN",
            transaction_type="LEASE",
            location="Abuja",
            location_scope=None,
            bedrooms=None,
            budget_min=None,
            budget_max=None,
            budget_is_approximate=None,
            timeline=None,
        ),
    ).json()
    assert created["classification"] == "COLD"

    updated = api_client.patch(
        f"/api/v1/leads/{created['id']}",
        json={
            "property_type": "APARTMENT",
            "transaction_type": "BUY",
            "location": "Lekki Phase 1",
            "location_scope": "SPECIFIC",
            "bedrooms": 3,
            "budget_min": 70000000,
            "budget_max": 80000000,
            "budget_is_approximate": False,
            "timeline": "IMMEDIATE",
        },
    )

    assert updated.status_code == 200
    lead = updated.json()
    assert lead["classification"] == "HOT"
    assert lead["score"] == 95
    assert lead["name"] == "Taylor Partial"
    assert lead["email"] == "taylor@example.test"
    assert lead["phone"] is None
    assert lead["source"] == "WEBSITE"
    assert lead["location"] == "Lekki Phase 1"


def test_patch_unknown_lead_returns_404(api_client):
    response = api_client.patch(
        "/api/v1/leads/00000000-0000-4000-8000-000000000001",
        json={"name": "Updated"},
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "query",
    [{"page": 0}, {"limit": 0}, {"limit": 101}],
)
def test_list_rejects_invalid_pagination(api_client, query):
    response = api_client.get("/api/v1/leads", params=query)

    assert response.status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {"transaction_type": "SELL"},
        {"budget_min": 90000000, "budget_max": 80000000},
        {"score": 99},
    ],
)
def test_create_rejects_invalid_or_untrusted_fields(api_client, payload):
    response = api_client.post(
        "/api/v1/leads",
        json=lead_payload(**payload),
    )

    assert response.status_code == 422


def test_patch_rejects_invalid_merged_budget_and_null_status(api_client):
    created = api_client.post("/api/v1/leads", json=lead_payload()).json()

    invalid_budget = api_client.patch(
        f"/api/v1/leads/{created['id']}",
        json={"budget_min": 90000000},
    )
    null_status = api_client.patch(
        f"/api/v1/leads/{created['id']}",
        json={"status": None},
    )

    assert invalid_budget.status_code == 422
    assert null_status.status_code == 422
