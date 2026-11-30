from urllib.parse import parse_qs, urlparse
from unittest.mock import AsyncMock

import pytest

from app.users.oauth_provider import OAuthIdentityError
from app.users.oauth_providers import GoogleOAuthProvider, YandexOAuthProvider


def test_google_authorization_url_contains_oauth_parameters():
    provider = GoogleOAuthProvider(
        "google-test-client",
        "google-test-secret",
        "http://localhost:8000/auth/google/callback",
    )

    parsed_url = urlparse(provider.get_authorization_url("test-state"))
    params = parse_qs(parsed_url.query)

    assert parsed_url.scheme == "https"
    assert parsed_url.netloc == "accounts.google.com"
    assert parsed_url.path == "/o/oauth2/v2/auth"
    assert params["client_id"] == ["google-test-client"]
    assert params["redirect_uri"] == [
        "http://localhost:8000/auth/google/callback"
    ]
    assert params["response_type"] == ["code"]
    assert params["state"] == ["test-state"]


async def test_google_profile_normalizes_verified_identity(monkeypatch):
    provider = GoogleOAuthProvider("client", "secret", "http://localhost/callback")
    get_userinfo = AsyncMock(
        return_value={
            "id": "google-user",
            "email": "Person@Example.com",
            "verified_email": True,
            "name": "Test Person",
        }
    )
    monkeypatch.setattr(provider, "_get_userinfo", get_userinfo)

    profile = await provider.get_profile("provider-token")

    assert profile.provider == "google"
    assert profile.provider_id == "google-user"
    assert profile.email == "person@example.com"
    assert profile.name == "Test Person"
    get_userinfo.assert_awaited_once_with("provider-token")


async def test_google_profile_rejects_unverified_email(monkeypatch):
    provider = GoogleOAuthProvider("client", "secret", "http://localhost/callback")
    monkeypatch.setattr(
        provider,
        "_get_userinfo",
        AsyncMock(
            return_value={
                "id": "google-user",
                "email": "person@example.com",
                "verified_email": False,
            }
        ),
    )

    with pytest.raises(OAuthIdentityError):
        await provider.get_profile("provider-token")


async def test_yandex_profile_uses_default_email_without_network(monkeypatch):
    provider = YandexOAuthProvider("client", "secret", "http://localhost/callback")
    get_userinfo = AsyncMock(
        return_value={
            "id": "yandex-user",
            "default_email": "Person@Example.com",
            "real_name": "Test Person",
        }
    )
    monkeypatch.setattr(provider, "_get_userinfo", get_userinfo)

    profile = await provider.get_profile("provider-token")

    assert profile.provider == "yandex"
    assert profile.provider_id == "yandex-user"
    assert profile.email == "person@example.com"
    assert profile.name == "Test Person"
    get_userinfo.assert_awaited_once_with(
        "provider-token",
        params={"format": "json"},
    )
