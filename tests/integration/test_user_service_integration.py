import jwt
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import StaticPool

from app.models import Base
from app.settings import settings
from app.users.dependencies import create_access_token, decode_access_token
from app.users.oauth_provider import OAuthProfile
from app.users.repository import UserRepository
from app.users.service import (
    IncorrectPassword,
    OAuthAccountConflict,
    UserAlreadyExists,
    UserNotFound,
    UserService,
)


@pytest_asyncio.fixture
async def user_service(mock_email_publisher):
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
    )
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async with AsyncSession(engine, expire_on_commit=False) as db:
        yield UserService(UserRepository(db), mock_email_publisher)

    await engine.dispose()


@pytest.mark.asyncio
async def test_create_user_hashes_password_and_login_returns_user(user_service):
    user = await user_service.create_user("alice", "secret")

    assert user.password != "secret"
    logged_in_user = await user_service.login("alice", "secret")
    assert logged_in_user.id == user.id


@pytest.mark.asyncio
async def test_create_user_rejects_duplicate_username(user_service):
    await user_service.create_user("alice", "secret")

    with pytest.raises(UserAlreadyExists):
        await user_service.create_user("alice", "different")


@pytest.mark.asyncio
async def test_login_rejects_unknown_user_and_wrong_password(user_service):
    with pytest.raises(UserNotFound):
        await user_service.login("missing", "secret")

    await user_service.create_user("alice", "secret")
    with pytest.raises(IncorrectPassword):
        await user_service.login("alice", "wrong")


def test_access_token_contains_user_id_and_expiration():
    token = create_access_token({"user_id": 42})

    payload = decode_access_token(token)
    assert payload["user_id"] == 42
    assert "exp" in payload


def test_access_token_rejects_invalid_signature():
    token = jwt.encode(
        {"user_id": 42},
        "wrong-secret-that-is-long-enough",
        algorithm=settings.algorithm,
    )

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token)


@pytest.mark.asyncio
async def test_google_login_creates_and_reuses_google_user(user_service):
    profile = OAuthProfile(
        provider="google",
        provider_id="google-123",
        email="alice@example.com",
        name="Alice",
    )
    user = await user_service.login_with_oauth(profile)

    assert user.email == "alice@example.com"
    assert user.google_id == "google-123"
    assert user.display_name == "Alice"
    assert user.password is None
    assert (await user_service.login_with_oauth(profile)).id == user.id


@pytest.mark.asyncio
async def test_google_login_links_existing_email_and_rejects_conflict(user_service):
    user = await user_service.create_user("alice", "secret")
    user.email = "alice@example.com"
    await user_service.user_repository.db.commit()

    profile = OAuthProfile(
        provider="google",
        provider_id="google-123",
        email="alice@example.com",
        name="Alice",
    )
    linked_user = await user_service.login_with_oauth(profile)
    assert linked_user.id == user.id
    assert linked_user.google_id == "google-123"

    conflicting_profile = OAuthProfile(
        provider="google",
        provider_id="google-456",
        email="alice@example.com",
        name="Alice",
    )
    with pytest.raises(OAuthAccountConflict):
        await user_service.login_with_oauth(conflicting_profile)


@pytest.mark.asyncio
async def test_oauth_providers_link_the_same_email_to_one_user(user_service):
    google_profile = OAuthProfile(
        provider="google",
        provider_id="google-123",
        email="alice@example.com",
        name="Alice",
    )
    yandex_profile = OAuthProfile(
        provider="yandex",
        provider_id="yandex-123",
        email="alice@example.com",
        name="Alice Yandex",
    )

    google_user = await user_service.login_with_oauth(google_profile)
    yandex_user = await user_service.login_with_oauth(yandex_profile)

    assert google_user.id == yandex_user.id
    assert yandex_user.google_id == "google-123"
    assert yandex_user.yandex_id == "yandex-123"
