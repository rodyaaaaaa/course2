from unittest.mock import AsyncMock

import pytest
import pytest_asyncio
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.models.base import Base
from app.settings import settings
from app.tasks.models import Categories, Tasks
from app.users.email_publisher import EmailPublisher
from app.users.models import User
from app.users.oauth_providers import GoogleOAuthProvider


@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def engine():
    database_url = make_url(settings.test_database_url)
    if (
        database_url.drivername != "postgresql+asyncpg"
        or database_url.database != "test_db"
    ):
        raise RuntimeError(
            "Integration tests require a PostgreSQL database named 'test_db'; "
            "refusing to connect."
        )

    test_engine = create_async_engine(settings.test_database_url)
    schema_created = False
    try:
        async with test_engine.begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)
            await connection.run_sync(Base.metadata.create_all)
        schema_created = True
        yield test_engine
    finally:
        try:
            if schema_created:
                async with test_engine.begin() as connection:
                    await connection.run_sync(Base.metadata.drop_all)
        finally:
            await test_engine.dispose()


@pytest_asyncio.fixture(loop_scope="session")
async def db_session(engine):
    session_factory = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    async with session_factory() as session:
        yield session

    async with engine.begin() as connection:
        for table in reversed(Base.metadata.sorted_tables):
            await connection.execute(table.delete())


@pytest.fixture
def mock_google_provider(monkeypatch):
    provider = GoogleOAuthProvider(
        "test-google-client",
        "test-google-secret",
        "http://localhost:8000/auth/google/callback",
    )
    monkeypatch.setattr(
        provider,
        "exchange_code",
        AsyncMock(return_value="mock-provider-token"),
    )
    monkeypatch.setattr(
        provider,
        "_get_userinfo",
        AsyncMock(
            return_value={
                "id": "google-user-id",
                "email": "new@example.com",
                "verified_email": True,
                "name": "New User",
            }
        ),
    )
    return provider


@pytest.fixture
def mock_email_publisher():
    publisher = AsyncMock(spec=EmailPublisher)
    publisher.publish.return_value = "test-correlation-id"
    return publisher
