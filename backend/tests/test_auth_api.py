from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from jose import jwt
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.security import verify_password
from app.db import Base
from app.db.session import get_db
from app.main import app
from app.models import User


_TEST_JWT_SECRET = "test-only-signing-key-not-for-production-123456"
_TEST_PASSWORD = "fictional-test-password-2026"


@pytest.fixture
def auth_api(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret", _TEST_JWT_SECRET)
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


def register_user(
    client: TestClient,
    *,
    name: str = "Fictional Test User",
    email: str = "fictional.user@example.test",
    password: str = _TEST_PASSWORD,
):
    return client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": password},
    )


def login_user(
    client: TestClient,
    *,
    email: str = "fictional.user@example.test",
    password: str = _TEST_PASSWORD,
):
    return client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )


def test_registration_hashes_password_and_returns_safe_profile(auth_api):
    client, session_factory = auth_api

    response = register_user(client)

    assert response.status_code == 201
    profile = response.json()
    assert profile["name"] == "Fictional Test User"
    assert profile["email"] == "fictional.user@example.test"
    assert "password" not in profile
    assert "password_hash" not in profile
    assert "role" not in profile
    with session_factory() as session:
        user = session.get(User, profile["id"])
        assert user is not None
        assert user.password_hash != _TEST_PASSWORD
        assert verify_password(_TEST_PASSWORD, user.password_hash)
        assert user.account_status == "ACTIVE"


def test_registration_rejects_duplicate_email_case_insensitively(auth_api):
    client, _ = auth_api
    first = register_user(client)
    duplicate = register_user(
        client,
        name="Another Fictional User",
        email="FICTIONAL.USER@EXAMPLE.TEST",
    )

    assert first.status_code == 201
    assert duplicate.status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {"name": " ", "email": "valid@example.test", "password": _TEST_PASSWORD},
        {"name": "Test", "email": "not-an-email", "password": _TEST_PASSWORD},
        {"name": "Test", "email": "valid@example.test", "password": "short"},
    ],
)
def test_registration_validates_name_email_and_password(auth_api, payload):
    client, _ = auth_api

    response = client.post("/api/v1/auth/register", json=payload)

    assert response.status_code == 422


def test_login_returns_jwt_and_accepts_email_case_insensitively(auth_api):
    client, _ = auth_api
    register = register_user(client)

    response = login_user(client, email="FICTIONAL.USER@EXAMPLE.TEST")

    assert register.status_code == 201
    assert response.status_code == 200
    result = response.json()
    assert result["access_token"]
    assert result["token_type"] == "bearer"
    assert result["expires_in"] == settings.access_token_expire_minutes * 60
    assert "password_hash" not in result


def test_login_rejects_unknown_user_and_wrong_password(auth_api):
    client, _ = auth_api
    register_user(client)

    wrong_password = login_user(client, password="incorrect-password")
    unknown_user = login_user(client, email="unknown@example.test")

    assert wrong_password.status_code == 401
    assert unknown_user.status_code == 401
    assert wrong_password.json() == unknown_user.json()


def test_inactive_user_cannot_login(auth_api):
    client, session_factory = auth_api
    register = register_user(client)
    with session_factory() as session:
        user = session.get(User, register.json()["id"])
        user.account_status = "INACTIVE"
        session.commit()

    response = login_user(client)

    assert response.status_code == 401


def test_me_requires_and_accepts_valid_jwt_without_exposing_hash(auth_api):
    client, _ = auth_api
    registered = register_user(client)
    token_response = login_user(client)
    token = token_response.json()["access_token"]

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert registered.status_code == 201
    assert response.status_code == 200
    profile = response.json()
    assert profile["id"] == registered.json()["id"]
    assert profile["email"] == "fictional.user@example.test"
    assert "password_hash" not in profile
    assert "password" not in profile


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer not-a-valid-token"},
        {"Authorization": "Basic not-a-bearer-token"},
    ],
)
def test_protected_endpoints_reject_missing_or_invalid_tokens(auth_api, headers):
    client, _ = auth_api

    current_user = client.get("/api/v1/auth/me", headers=headers)
    user_list = client.get("/api/v1/users", headers=headers)

    assert current_user.status_code == 401
    assert user_list.status_code == 401


def test_protected_endpoint_rejects_expired_jwt(auth_api):
    client, _ = auth_api
    register = register_user(client)
    expired_token = jwt.encode(
        {
            "sub": register.json()["id"],
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
        },
        _TEST_JWT_SECRET,
        algorithm=settings.jwt_algorithm,
    )

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )

    assert response.status_code == 401


def test_user_list_is_paginated_and_never_returns_password_hashes(auth_api):
    client, _ = auth_api
    register_user(client)
    register_user(
        client,
        name="Fictional User Two",
        email="user.two@example.test",
    )
    register_user(
        client,
        name="Fictional User Three",
        email="user.three@example.test",
    )
    token = login_user(client).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    first_page = client.get(
        "/api/v1/users",
        params={"page": 1, "limit": 2},
        headers=headers,
    )
    second_page = client.get(
        "/api/v1/users",
        params={"page": 2, "limit": 2},
        headers=headers,
    )

    assert first_page.status_code == 200
    assert len(first_page.json()["items"]) == 2
    assert first_page.json()["total"] == 3
    assert first_page.json()["total_pages"] == 2
    assert len(second_page.json()["items"]) == 1
    for user in first_page.json()["items"] + second_page.json()["items"]:
        assert set(user) == {
            "id",
            "name",
            "email",
            "account_status",
            "created_at",
            "updated_at",
        }
        assert "password_hash" not in user


@pytest.mark.parametrize(
    "query",
    [{"page": 0}, {"limit": 0}, {"limit": 101}],
)
def test_user_list_rejects_invalid_pagination(auth_api, query):
    client, _ = auth_api
    register_user(client)
    token = login_user(client).json()["access_token"]

    response = client.get(
        "/api/v1/users",
        params=query,
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422


def test_login_fails_closed_when_jwt_secret_is_a_placeholder(
    auth_api,
    monkeypatch,
):
    client, _ = auth_api
    register_user(client)
    monkeypatch.setattr(settings, "jwt_secret", "change-me-to-a-long-random-string")

    response = login_user(client)

    assert response.status_code == 503
