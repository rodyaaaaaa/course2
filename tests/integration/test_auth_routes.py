import asyncio
from typing import Annotated
from urllib.parse import parse_qs, urlparse

import app.users.oauth_providers as oauth_providers
import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from app.dependencies.health import get_health_service
from app.main import app
from app.models import Base
from app.tasks.dependencies import get_tasks_service
from app.users.dependencies import (
    decode_access_token,
    get_google_oauth_service,
    get_user_service,
    get_yandex_oauth_service,
)
from app.users.email_publisher import EmailPublisher
from app.users.oauth import OAuthService
from app.users.oauth_providers import GoogleOAuthProvider, YandexOAuthProvider
from app.users.service import UserService
from infrastructure.database import get_db_session


class EmptyTaskService:
    async def get_tasks(self):
        return []


@pytest.fixture
def api_client(tmp_path, monkeypatch, mock_email_publisher):
    database_path = (tmp_path / "auth.sqlite").as_posix()
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{database_path}",
        poolclass=NullPool,
    )

    async def create_tables():
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    async def connect_email_publisher(cls, rabbitmq_url):
        return mock_email_publisher

    monkeypatch.setattr(
        EmailPublisher,
        "connect",
        classmethod(connect_email_publisher),
    )
    asyncio.run(create_tables())
    original_overrides = app.dependency_overrides.copy()

    async def override_db_session():
        async with AsyncSession(engine, expire_on_commit=False) as session:
            yield session

    def override_google_oauth_service(
        user_service: Annotated[UserService, Depends(get_user_service)],
    ) -> OAuthService:
        return OAuthService(
            GoogleOAuthProvider(
                "google-client",
                "google-secret",
                "http://localhost:8000/auth/google/callback",
            ),
            user_service,
        )

    def override_yandex_oauth_service(
        user_service: Annotated[UserService, Depends(get_user_service)],
    ) -> OAuthService:
        return OAuthService(
            YandexOAuthProvider(
                "yandex-client",
                "yandex-secret",
                "http://localhost:8000/auth/yandex/callback",
            ),
            user_service,
        )

    app.dependency_overrides[get_db_session] = override_db_session
    app.dependency_overrides[get_tasks_service] = EmptyTaskService
    app.dependency_overrides[get_google_oauth_service] = (
        override_google_oauth_service
    )
    app.dependency_overrides[get_yandex_oauth_service] = (
        override_yandex_oauth_service
    )
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original_overrides)
        asyncio.run(engine.dispose())


def _mock_provider_requests(monkeypatch, provider, userinfo):
    class FakeResponse:
        def __init__(self, data):
            self.data = data

        def raise_for_status(self):
            pass

        def json(self):
            return self.data

    class FakeAsyncClient:
        def __init__(self, timeout):
            assert timeout == 10.0

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc_value, traceback):
            pass

        async def request(self, method, url, **kwargs):
            if method == "POST":
                assert url == provider.token_endpoint
                assert kwargs["data"]["grant_type"] == "authorization_code"
                return FakeResponse({"access_token": "provider-access-token"})

            assert method == "GET"
            assert url == provider.userinfo_endpoint
            assert kwargs["headers"]["Authorization"] == (
                f"{provider.authorization_scheme} provider-access-token"
            )
            return FakeResponse(userinfo)

    monkeypatch.setattr(
        oauth_providers.httpx,
        "AsyncClient",
        FakeAsyncClient,
    )


def test_registration_login_and_task_auth(api_client, mock_email_publisher):
    assert api_client.get("/task/all").status_code == 401

    registration = api_client.post(
        "/auth/register",
        json={
            "username": "alice",
            "password": "secret",
            "email": "alice@example.com",
        },
    )
    assert registration.status_code == 201
    mock_email_publisher.publish.assert_awaited_once()
    welcome_email = mock_email_publisher.publish.await_args.args[0]
    assert welcome_email.user_email == "alice@example.com"
    assert welcome_email.subject == "Welcome"
    registration_data = registration.json()
    assert decode_access_token(registration_data["access_token"])["user_id"] == (
        registration_data["user_id"]
    )

    duplicate = api_client.post(
        "/auth/register",
        json={
            "username": "alice",
            "password": "secret",
            "email": "alice@example.com",
        },
    )
    assert duplicate.status_code == 409

    login = api_client.post(
        "/auth/login",
        json={"username": "alice", "password": "secret"},
    )
    assert login.status_code == 200

    response = api_client.get(
        "/task/all",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )
    assert response.status_code == 200
    assert response.json() == []


def test_send_email_endpoint_returns_correlation_id(
    api_client,
    mock_email_publisher,
):
    response = api_client.post(
        "/send-email/",
        json={
            "subject": "Test",
            "user_email": "alice@example.com",
            "message": "Test message",
        },
    )

    assert response.status_code == 202
    assert response.json() == {
        "status": "queued",
        "correlation_id": "test-correlation-id",
    }
    mock_email_publisher.publish.assert_awaited_once()


def test_database_ping_reports_unavailable_when_connection_is_refused(api_client):
    class UnavailableHealthService:
        async def check_database(self):
            raise ConnectionRefusedError("database is unavailable")

    app.dependency_overrides[get_health_service] = UnavailableHealthService

    response = api_client.get("/ping/db")

    assert response.status_code == 503
    assert response.json()["message"] == "postgres is unavailable"


def test_google_login_redirects_with_state_cookie(api_client):
    response = api_client.get("/auth/google/login", follow_redirects=False)

    assert response.status_code == 307
    redirect = urlparse(response.headers["location"])
    query = parse_qs(redirect.query)
    assert redirect.netloc == "accounts.google.com"
    assert query["client_id"] == ["google-client"]
    assert query["redirect_uri"] == [
        "http://localhost:8000/auth/google/callback"
    ]
    assert query["scope"] == ["openid email profile"]
    assert response.cookies.get("google_oauth_state") == query["state"][0]


def test_yandex_login_uses_requested_id_and_email_scopes(api_client):
    response = api_client.get("/auth/yandex/login", follow_redirects=False)

    assert response.status_code == 307
    redirect = urlparse(response.headers["location"])
    query = parse_qs(redirect.query)
    assert redirect.netloc == "oauth.yandex.com"
    assert query["client_id"] == ["yandex-client"]
    assert query["redirect_uri"] == [
        "http://localhost:8000/auth/yandex/callback"
    ]
    assert query["scope"] == ["login:info,login:email"]
    assert response.cookies.get("yandex_oauth_state") == query["state"][0]


def test_google_callback_keeps_google_login_working(api_client, monkeypatch):
    _mock_provider_requests(
        monkeypatch,
        GoogleOAuthProvider(
            "google-client",
            "google-secret",
            "http://localhost:8000/auth/google/callback",
        ),
        {
            "id": "google-user-id",
            "email": "alice@example.com",
            "verified_email": True,
            "name": "Alice",
        },
    )
    api_client.cookies.set(
        "google_oauth_state",
        "expected-state",
        path="/auth/google/callback",
    )

    response = api_client.get(
        "/auth/google/callback",
        params={"code": "authorization-code", "state": "expected-state"},
    )

    assert response.status_code == 200
    data = response.json()
    assert decode_access_token(data["access_token"])["user_id"] == data["user_id"]


def test_yandex_callback_sends_oauth_auth_header_and_returns_our_jwt(
    api_client,
    monkeypatch,
):
    _mock_provider_requests(
        monkeypatch,
        YandexOAuthProvider(
            "yandex-client",
            "yandex-secret",
            "http://localhost:8000/auth/yandex/callback",
        ),
        {
            "id": "yandex-user-id",
            "default_email": "alice@example.com",
            "real_name": "Alice",
        },
    )
    api_client.cookies.set(
        "yandex_oauth_state",
        "expected-state",
        path="/auth/yandex/callback",
    )

    response = api_client.get(
        "/auth/yandex/callback",
        params={"code": "authorization-code", "state": "expected-state"},
    )

    assert response.status_code == 200
    data = response.json()
    assert decode_access_token(data["access_token"])["user_id"] == data["user_id"]
