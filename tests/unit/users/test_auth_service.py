from app.users.oauth import OAuthService
from app.users.oauth_provider import OAuthProfile


async def test_oauth_service_authenticates_and_delegates_user_login(
    mock_oauth_provider,
    mock_user_service,
    user_factory,
):
    profile = OAuthProfile(
        provider="google",
        provider_id="google-123",
        email="person@example.com",
        name="Test Person",
    )
    user = user_factory(username="person")
    mock_oauth_provider.exchange_code.return_value = "provider-token"
    mock_oauth_provider.get_profile.return_value = profile
    mock_user_service.login_with_oauth.return_value = user
    service = OAuthService(mock_oauth_provider, mock_user_service)

    result = await service.login_with_code("authorization-code")

    assert result is user
    mock_oauth_provider.exchange_code.assert_awaited_once_with(
        "authorization-code"
    )
    mock_oauth_provider.get_profile.assert_awaited_once_with("provider-token")
    mock_user_service.login_with_oauth.assert_awaited_once_with(profile)
