import pytest
from sqlalchemy import func, select

from app.users.models import User
from app.users.oauth import OAuthService
from app.users.repository import UserRepository
from app.users.service import UserService

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def test_google_auth_creates_new_user(
    db_session,
    mock_google_provider,
    mock_email_publisher,
):
    user_repository = UserRepository(db_session)
    auth_service = OAuthService(
        mock_google_provider,
        UserService(user_repository, mock_email_publisher),
    )

    user = await auth_service.login_with_code("fake-code")
    stored_user = await user_repository.get_user_by_email("new@example.com")

    assert stored_user is not None
    assert stored_user.id == user.id
    assert stored_user.google_id == "google-user-id"
    assert stored_user.password is None
    mock_google_provider.exchange_code.assert_awaited_once_with("fake-code")
    mock_google_provider._get_userinfo.assert_awaited_once_with(
        "mock-provider-token"
    )


async def test_google_auth_logs_in_existing_user_without_duplicate(
    db_session,
    mock_google_provider,
    mock_email_publisher,
):
    existing_user = User(
        username="old-user",
        password=None,
        email="old@example.com",
        display_name="Old User",
    )
    db_session.add(existing_user)
    await db_session.commit()
    await db_session.refresh(existing_user)
    mock_google_provider._get_userinfo.return_value = {
        "id": "google-user-id",
        "email": "old@example.com",
        "verified_email": True,
        "name": "Old User",
    }

    user_repository = UserRepository(db_session)
    auth_service = OAuthService(
        mock_google_provider,
        UserService(user_repository, mock_email_publisher),
    )
    authenticated_user = await auth_service.login_with_code("fake-code")
    user_count = await db_session.scalar(select(func.count()).select_from(User))

    assert authenticated_user.id == existing_user.id
    assert authenticated_user.google_id == "google-user-id"
    assert user_count == 1
