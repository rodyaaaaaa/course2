from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

import auth
from dependency import get_tasks_service, get_user_repository, get_user_service
from main import app
from models import Base
from repository import UserRepository
from security import decode_access_token
from service.user import UserService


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
        service = UserService(repository)
        app.dependency_overrides[get_user_service] = lambda: service
        app.dependency_overrides[get_user_repository] = lambda: repository
        app.dependency_overrides[get_tasks_service] = EmptyTaskService
        try:
            with TestClient(app) as client:
                yield client
        finally:
            app.dependency_overrides.clear()
            app.dependency_overrides.update(original_overrides)
    engine.dispose()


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


def test_google_login_redirects_with_state_cookie(api_client, monkeypatch):
    monkeypatch.setattr(
        auth,
        "settings",
        SimpleNamespace(
            google_client_id="client-id",
            google_client_secret="client-secret",
            google_redirect_uri="http://localhost:8000/auth/google/callback",
        ),
    )

    response = api_client.get("/auth/google/login", follow_redirects=False)

    assert response.status_code == 307
    redirect = urlparse(response.headers["location"])
    query = parse_qs(redirect.query)
    assert redirect.netloc == "accounts.google.com"
    assert query["client_id"] == ["client-id"]
    assert query["redirect_uri"] == [
        "http://localhost:8000/auth/google/callback"
    ]
    assert query["scope"] == ["openid email profile"]
    assert response.cookies.get("google_oauth_state") == query["state"][0]


def test_google_callback_fetches_verified_identity_and_returns_our_jwt(
    api_client,
    monkeypatch,
):
    monkeypatch.setattr(
        auth,
        "settings",
        SimpleNamespace(
            google_client_id="client-id",
            google_client_secret="client-secret",
            google_redirect_uri="http://localhost:8000/auth/google/callback",
        ),
    )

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

        async def post(self, url, data):
            assert url == auth.GOOGLE_TOKEN_URL
            assert data["grant_type"] == "authorization_code"
            return FakeResponse({"access_token": "google-access-token"})

        async def get(self, url, headers):
            assert url == auth.GOOGLE_USERINFO_URL
            assert headers["Authorization"] == "Bearer google-access-token"
            return FakeResponse(
                {
                    "id": "google-user-id",
                    "email": "alice@example.com",
                    "verified_email": True,
                }
            )

    monkeypatch.setattr(auth.httpx, "AsyncClient", FakeAsyncClient)
    api_client.cookies.set(
        auth.GOOGLE_STATE_COOKIE,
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
