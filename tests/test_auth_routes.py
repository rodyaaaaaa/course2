from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from dependency import (
    get_google_oauth_service,
    get_tasks_service,
    get_user_repository,
    get_user_service,
    get_yandex_oauth_service,
)
from main import app
from models import Base
from repository import UserRepository
from security import decode_access_token
from service.oauth import OAuthService
from service.oauth_providers import GoogleOAuthProvider, YandexOAuthProvider
from service.user import UserService
import service.oauth_providers as oauth_providers


class EmptyTaskService:
    def get_tasks(self):
        return []


@pytest.fixture
def api_client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    original_overrides = app.dependency_overrides.copy()

    with Session(engine) as db:
        repository = UserRepository(db)
        user_service = UserService(repository)
        app.dependency_overrides[get_user_service] = lambda: user_service
        app.dependency_overrides[get_user_repository] = lambda: repository
        app.dependency_overrides[get_tasks_service] = EmptyTaskService
        app.dependency_overrides[get_google_oauth_service] = lambda: OAuthService(
            GoogleOAuthProvider(
                "google-client",
                "google-secret",
                "http://localhost:8000/auth/google/callback",
            ),
            user_service,
        )
        app.dependency_overrides[get_yandex_oauth_service] = lambda: OAuthService(
            YandexOAuthProvider(
                "yandex-client",
                "yandex-secret",
                "http://localhost:8000/auth/yandex/callback",
            ),
            user_service,
        )
        try:
            with TestClient(app) as client:
                yield client
        finally:
            app.dependency_overrides.clear()
            app.dependency_overrides.update(original_overrides)
    engine.dispose()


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


def test_registration_login_and_task_auth(api_client):
    assert api_client.get("/task/all").status_code == 401

    registration = api_client.post(
        "/auth/register",
        json={"username": "alice", "password": "secret"},
    )
    assert registration.status_code == 201
    registration_data = registration.json()
    assert decode_access_token(registration_data["access_token"])["user_id"] == (
        registration_data["user_id"]
    )

    duplicate = api_client.post(
        "/auth/register",
        json={"username": "alice", "password": "secret"},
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
    from service.oauth_providers import GoogleOAuthProvider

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
    from service.oauth_providers import YandexOAuthProvider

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
