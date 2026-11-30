from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base
from app.db.session import get_db
from app.main import app
from app.models import Message


@pytest.fixture
def conversation_api():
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
        json={"name": "Conversation Test Lead"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def create_conversation(
    client: TestClient,
    lead_id: str,
    *,
    external_id: str = "external-conversation-001",
) -> dict:
    response = client.post(
        "/api/v1/conversations",
        json={
            "lead_id": lead_id,
            "channel": "WEB",
            "external_conversation_id": external_id,
        },
    )
    assert response.status_code == 201
    return response.json()


def message_payload(
    *,
    direction: str = "INBOUND",
    sender_type: str = "CUSTOMER",
    content: str = "A fictional test message",
    external_message_id: str | None = None,
) -> dict:
    return {
        "direction": direction,
        "sender_type": sender_type,
        "content": content,
        "external_message_id": external_message_id,
    }


def test_create_and_retrieve_conversation(conversation_api):
    client, _ = conversation_api
    lead_id = create_lead(client)

    created = create_conversation(client, lead_id)
    retrieved = client.get(f"/api/v1/conversations/{created['id']}")

    assert created["lead_id"] == lead_id
    assert created["channel"] == "WEB"
    assert created["external_conversation_id"] == "external-conversation-001"
    assert created["status"] == "ACTIVE"
    assert retrieved.status_code == 200
    assert retrieved.json()["id"] == created["id"]


def test_create_conversation_requires_an_existing_lead(conversation_api):
    client, _ = conversation_api

    missing_lead = client.post(
        "/api/v1/conversations",
        json={
            "lead_id": "00000000-0000-4000-8000-000000000001",
            "channel": "WEB",
        },
    )
    invalid_lead_id = client.post(
        "/api/v1/conversations",
        json={"lead_id": "not-a-uuid", "channel": "WEB"},
    )

    assert missing_lead.status_code == 404
    assert invalid_lead_id.status_code == 422


def test_list_lead_conversations_paginates_and_checks_lead(conversation_api):
    client, _ = conversation_api
    lead_id = create_lead(client)
    for number in range(3):
        create_conversation(
            client,
            lead_id,
            external_id=f"external-conversation-{number}",
        )

    first_page = client.get(
        f"/api/v1/leads/{lead_id}/conversations",
        params={"page": 1, "limit": 2},
    )
    second_page = client.get(
        f"/api/v1/leads/{lead_id}/conversations",
        params={"page": 2, "limit": 2},
    )
    missing_lead = client.get(
        "/api/v1/leads/00000000-0000-4000-8000-000000000001/conversations"
    )

    assert first_page.status_code == 200
    assert len(first_page.json()["items"]) == 2
    assert first_page.json()["total"] == 3
    assert first_page.json()["total_pages"] == 2
    assert len(second_page.json()["items"]) == 1
    assert missing_lead.status_code == 404


def test_add_inbound_and_outbound_messages(conversation_api):
    client, _ = conversation_api
    lead_id = create_lead(client)
    conversation = create_conversation(client, lead_id)

    inbound = client.post(
        f"/api/v1/conversations/{conversation['id']}/messages",
        json=message_payload(external_message_id="external-message-in"),
    )
    outbound = client.post(
        f"/api/v1/conversations/{conversation['id']}/messages",
        json=message_payload(
            direction="OUTBOUND",
            sender_type="BOT",
            content="A fictional response",
            external_message_id="external-message-out",
        ),
    )

    assert inbound.status_code == 201
    assert inbound.json()["conversation_id"] == conversation["id"]
    assert inbound.json()["direction"] == "INBOUND"
    assert inbound.json()["sender_type"] == "CUSTOMER"
    assert outbound.status_code == 201
    assert outbound.json()["direction"] == "OUTBOUND"
    assert outbound.json()["sender_type"] == "BOT"


def test_message_list_is_chronological_and_paginated(conversation_api):
    client, session_factory = conversation_api
    lead_id = create_lead(client)
    conversation = create_conversation(client, lead_id)
    message_ids = []
    for index in range(3):
        response = client.post(
            f"/api/v1/conversations/{conversation['id']}/messages",
            json=message_payload(
                content=f"Fictional message {index}",
                external_message_id=f"external-message-{index}",
            ),
        )
        assert response.status_code == 201
        message_ids.append(response.json()["id"])

    with session_factory() as session:
        session.get(Message, message_ids[0]).created_at = datetime(
            2025, 1, 3, tzinfo=timezone.utc
        )
        session.get(Message, message_ids[1]).created_at = datetime(
            2025, 1, 1, tzinfo=timezone.utc
        )
        session.get(Message, message_ids[2]).created_at = datetime(
            2025, 1, 2, tzinfo=timezone.utc
        )
        session.commit()

    first_page = client.get(
        f"/api/v1/conversations/{conversation['id']}/messages",
        params={"page": 1, "limit": 2},
    )
    second_page = client.get(
        f"/api/v1/conversations/{conversation['id']}/messages",
        params={"page": 2, "limit": 2},
    )

    assert first_page.status_code == 200
    assert [message["id"] for message in first_page.json()["items"]] == [
        message_ids[1],
        message_ids[2],
    ]
    assert first_page.json()["total"] == 3
    assert first_page.json()["total_pages"] == 2
    assert [message["id"] for message in second_page.json()["items"]] == [
        message_ids[0]
    ]


def test_duplicate_external_message_returns_conflict_without_duplicate_row(
    conversation_api,
):
    client, _ = conversation_api
    lead_id = create_lead(client)
    conversation = create_conversation(client, lead_id)
    endpoint = f"/api/v1/conversations/{conversation['id']}/messages"
    payload = message_payload(external_message_id="provider-message-123")

    first = client.post(endpoint, json=payload)
    duplicate = client.post(endpoint, json=payload)
    messages = client.get(endpoint)

    assert first.status_code == 201
    assert duplicate.status_code == 409
    assert messages.json()["total"] == 1


def test_missing_conversation_returns_not_found(conversation_api):
    client, _ = conversation_api
    conversation_id = "00000000-0000-4000-8000-000000000001"

    retrieved = client.get(f"/api/v1/conversations/{conversation_id}")
    created_message = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json=message_payload(),
    )
    listed_messages = client.get(
        f"/api/v1/conversations/{conversation_id}/messages"
    )

    assert retrieved.status_code == 404
    assert created_message.status_code == 404
    assert listed_messages.status_code == 404


@pytest.mark.parametrize(
    "payload",
    [
        {"direction": "SIDEWAYS", "sender_type": "CUSTOMER", "content": "text"},
        {"direction": "INBOUND", "sender_type": "UNKNOWN", "content": "text"},
        {"direction": "INBOUND", "sender_type": "CUSTOMER", "content": "  "},
        {"direction": "INBOUND", "sender_type": "CUSTOMER"},
    ],
)
def test_message_validation_rejects_invalid_direction_sender_or_content(
    conversation_api,
    payload,
):
    client, _ = conversation_api
    lead_id = create_lead(client)
    conversation = create_conversation(client, lead_id)

    response = client.post(
        f"/api/v1/conversations/{conversation['id']}/messages",
        json=payload,
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "query",
    [{"page": 0}, {"limit": 0}, {"limit": 101}],
)
def test_conversation_and_message_pagination_rejects_invalid_values(
    conversation_api,
    query,
):
    client, _ = conversation_api
    lead_id = create_lead(client)
    conversation = create_conversation(client, lead_id)

    conversation_page = client.get(
        f"/api/v1/leads/{lead_id}/conversations",
        params=query,
    )
    message_page = client.get(
        f"/api/v1/conversations/{conversation['id']}/messages",
        params=query,
    )

    assert conversation_page.status_code == 422
    assert message_page.status_code == 422
