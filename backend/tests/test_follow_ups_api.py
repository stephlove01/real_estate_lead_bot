from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base
from app.db.session import get_db
from app.main import app
from app.models import User


@pytest.fixture
def follow_up_api():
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
            yield client, session_factory
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()


def create_lead(client: TestClient) -> str:
    response = client.post(
        "/api/v1/leads",
        json={"name": "Follow-up Test Lead"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def create_user(session_factory) -> str:
    user_id = str(uuid4())
    with session_factory() as session:
        session.add(
            User(
                id=user_id,
                name="Follow-up Test Agent",
                email=f"{user_id}@example.test",
                password_hash="test-only-not-a-real-password-hash",
                role="SALES_AGENT",
            )
        )
        session.commit()
    return user_id


def follow_up_payload(
    lead_id: str,
    *,
    scheduled_at: str = "2030-04-15T10:30:00+02:00",
    assigned_to: str | None = None,
) -> dict:
    return {
        "lead_id": lead_id,
        "type": "CALL",
        "scheduled_at": scheduled_at,
        "assigned_to": assigned_to,
        "notes": "Fictional test follow-up.",
    }


def create_follow_up(
    client: TestClient,
    lead_id: str,
    *,
    scheduled_at: str = "2030-04-15T10:30:00+02:00",
    assigned_to: str | None = None,
) -> dict:
    response = client.post(
        "/api/v1/follow-ups",
        json=follow_up_payload(
            lead_id,
            scheduled_at=scheduled_at,
            assigned_to=assigned_to,
        ),
    )
    assert response.status_code == 201
    return response.json()


def test_create_follow_up_with_existing_lead_and_assignee(follow_up_api):
    client, session_factory = follow_up_api
    lead_id = create_lead(client)
    assigned_to = create_user(session_factory)

    response = client.post(
        "/api/v1/follow-ups",
        json=follow_up_payload(lead_id, assigned_to=assigned_to),
    )

    assert response.status_code == 201
    result = response.json()
    assert result["lead_id"] == lead_id
    assert result["assigned_to"] == assigned_to
    assert result["type"] == "CALL"
    assert result["status"] == "PENDING"
    assert result["completed_at"] is None
    assert result["scheduled_at"] == "2030-04-15T08:30:00Z"


def test_create_follow_up_requires_existing_lead_and_assignee(follow_up_api):
    client, _ = follow_up_api
    missing_lead = str(uuid4())
    missing_assignee = str(uuid4())

    lead_response = client.post(
        "/api/v1/follow-ups",
        json=follow_up_payload(missing_lead),
    )
    assignee_response = client.post(
        "/api/v1/follow-ups",
        json=follow_up_payload(create_lead(client), assigned_to=missing_assignee),
    )

    assert lead_response.status_code == 404
    assert assignee_response.status_code == 404


def test_retrieve_follow_up_and_return_not_found(follow_up_api):
    client, _ = follow_up_api
    follow_up = create_follow_up(client, create_lead(client))

    found = client.get(f"/api/v1/follow-ups/{follow_up['id']}")
    missing = client.get(f"/api/v1/follow-ups/{uuid4()}")
    invalid_id = client.get("/api/v1/follow-ups/not-a-uuid")

    assert found.status_code == 200
    assert found.json()["id"] == follow_up["id"]
    assert missing.status_code == 404
    assert invalid_id.status_code == 422


def test_list_lead_follow_ups_is_chronological_and_paginated(follow_up_api):
    client, _ = follow_up_api
    lead_id = create_lead(client)
    scheduled_dates = [
        "2030-04-17T10:00:00Z",
        "2030-04-15T10:00:00Z",
        "2030-04-16T10:00:00Z",
    ]
    created = [
        create_follow_up(client, lead_id, scheduled_at=value)
        for value in scheduled_dates
    ]

    first_page = client.get(
        f"/api/v1/leads/{lead_id}/follow-ups",
        params={"page": 1, "limit": 2},
    )
    second_page = client.get(
        f"/api/v1/leads/{lead_id}/follow-ups",
        params={"page": 2, "limit": 2},
    )
    missing_lead = client.get(
        f"/api/v1/leads/{uuid4()}/follow-ups",
    )

    expected_order = [created[1]["id"], created[2]["id"], created[0]["id"]]
    assert first_page.status_code == 200
    assert [item["id"] for item in first_page.json()["items"]] == expected_order[:2]
    assert first_page.json()["total"] == 3
    assert first_page.json()["total_pages"] == 2
    assert [item["id"] for item in second_page.json()["items"]] == expected_order[2:]
    assert missing_lead.status_code == 404


def test_patch_follow_up_preserves_omitted_fields(follow_up_api):
    client, session_factory = follow_up_api
    lead_id = create_lead(client)
    assigned_to = create_user(session_factory)
    follow_up = create_follow_up(client, lead_id, assigned_to=assigned_to)

    response = client.patch(
        f"/api/v1/follow-ups/{follow_up['id']}",
        json={
            "scheduled_at": "2030-05-01T12:00:00Z",
            "notes": "Updated fictional note.",
        },
    )

    assert response.status_code == 200
    updated = response.json()
    assert updated["scheduled_at"] == "2030-05-01T12:00:00Z"
    assert updated["notes"] == "Updated fictional note."
    assert updated["type"] == "CALL"
    assert updated["assigned_to"] == assigned_to
    assert updated["lead_id"] == lead_id
    assert updated["status"] == "PENDING"


def test_patch_can_clear_assignee_and_missing_follow_up_is_not_found(
    follow_up_api,
):
    client, session_factory = follow_up_api
    assigned_to = create_user(session_factory)
    follow_up = create_follow_up(
        client,
        create_lead(client),
        assigned_to=assigned_to,
    )

    cleared = client.patch(
        f"/api/v1/follow-ups/{follow_up['id']}",
        json={"assigned_to": None},
    )
    missing = client.patch(
        f"/api/v1/follow-ups/{uuid4()}",
        json={"notes": "No such follow-up."},
    )

    assert cleared.status_code == 200
    assert cleared.json()["assigned_to"] is None
    assert missing.status_code == 404


def test_complete_sets_status_and_completion_time(follow_up_api):
    client, _ = follow_up_api
    follow_up = create_follow_up(client, create_lead(client))

    response = client.post(
        f"/api/v1/follow-ups/{follow_up['id']}/complete",
    )

    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "COMPLETED"
    assert result["completed_at"] is not None
    assert datetime.fromisoformat(
        result["completed_at"].replace("Z", "+00:00")
    ).tzinfo == timezone.utc


def test_cancel_sets_cancelled_status_without_completion_time(follow_up_api):
    client, _ = follow_up_api
    follow_up = create_follow_up(client, create_lead(client))

    response = client.post(
        f"/api/v1/follow-ups/{follow_up['id']}/cancel",
    )

    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"
    assert response.json()["completed_at"] is None


@pytest.mark.parametrize(
    ("initial_action", "next_action"),
    [
        ("complete", "complete"),
        ("cancel", "cancel"),
        ("complete", "cancel"),
        ("cancel", "complete"),
    ],
)
def test_terminal_follow_up_status_cannot_transition_again(
    follow_up_api,
    initial_action,
    next_action,
):
    client, _ = follow_up_api
    follow_up = create_follow_up(client, create_lead(client))

    first = client.post(
        f"/api/v1/follow-ups/{follow_up['id']}/{initial_action}",
    )
    second = client.post(
        f"/api/v1/follow-ups/{follow_up['id']}/{next_action}",
    )

    assert first.status_code == 200
    assert second.status_code == 409


def test_terminal_follow_up_cannot_be_patched(follow_up_api):
    client, _ = follow_up_api
    follow_up = create_follow_up(client, create_lead(client))
    completed = client.post(
        f"/api/v1/follow-ups/{follow_up['id']}/complete",
    )

    response = client.patch(
        f"/api/v1/follow-ups/{follow_up['id']}",
        json={"notes": "Attempt to modify a completed record."},
    )

    assert completed.status_code == 200
    assert response.status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {"lead_id": "not-a-uuid", "type": "CALL", "scheduled_at": "2030-04-15T10:00:00Z"},
        {"type": "CALL", "scheduled_at": "2030-04-15T10:00:00Z"},
        {"lead_id": str(uuid4()), "type": "INVALID", "scheduled_at": "2030-04-15T10:00:00Z"},
        {"lead_id": str(uuid4()), "type": "CALL", "scheduled_at": "2030-04-15T10:00:00"},
        {"lead_id": str(uuid4()), "type": "CALL", "scheduled_at": "2030-04-15T10:00:00Z", "status": "COMPLETED"},
    ],
)
def test_create_follow_up_rejects_invalid_request_data(follow_up_api, payload):
    client, _ = follow_up_api

    response = client.post("/api/v1/follow-ups", json=payload)

    assert response.status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"type": None},
        {"scheduled_at": None},
        {"scheduled_at": "2030-04-15T10:00:00"},
        {"status": "COMPLETED"},
    ],
)
def test_patch_rejects_empty_or_invalid_changes(follow_up_api, payload):
    client, _ = follow_up_api
    follow_up = create_follow_up(client, create_lead(client))

    response = client.patch(
        f"/api/v1/follow-ups/{follow_up['id']}",
        json=payload,
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "query",
    [{"page": 0}, {"limit": 0}, {"limit": 101}],
)
def test_follow_up_pagination_rejects_invalid_values(follow_up_api, query):
    client, _ = follow_up_api
    lead_id = create_lead(client)

    response = client.get(
        f"/api/v1/leads/{lead_id}/follow-ups",
        params=query,
    )

    assert response.status_code == 422
