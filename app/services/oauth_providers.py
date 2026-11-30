from abc import ABC, abstractmethod
from typing import Any
from urllib.parse import urlencode

import httpx

from app.services.oauth_provider import (
    OAuthConfigurationError,
    OAuthIdentityError,
    OAuthProfile,
    OAuthProviderError,
    OAuthProviderName,
)


class BaseOAuthProvider(ABC):
    provider_name: OAuthProviderName
    authorization_endpoint: str
    token_endpoint: str
    userinfo_endpoint: str
    scope: str
    authorization_scheme: str

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        redirect_uri: str,
    ):
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri

    def get_authorization_url(self, state: str) -> str:
        self._require_configuration()
        return f"{self.authorization_endpoint}?{urlencode(self._authorization_params(state))}"

    def _authorization_params(self, state: str) -> dict[str, str]:
        return {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": self.scope,
            "state": state,
        }

    async def _get_userinfo(
        self,
        access_token: str,
        params: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        return await self._request_json(
            "GET",
            self.userinfo_endpoint,
            params=params,
            headers={
                "Authorization": f"{self.authorization_scheme} {access_token}"
            },
        )

    async def exchange_code(self, code: str) -> str:
        self._require_configuration()
        payload = await self._request_json(
            "POST",
            self.token_endpoint,
            data={
                "code": code,
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "redirect_uri": self.redirect_uri,
                "grant_type": "authorization_code",
            },
        )
        access_token = payload.get("access_token")
        if not isinstance(access_token, str) or not access_token:
            raise OAuthProviderError("Provider did not return an access token")
        return access_token

    async def _request_json(self, method: str, url: str, **kwargs: Any) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.request(method, url, **kwargs)
                response.raise_for_status()
                payload = response.json()
        except httpx.HTTPError as exc:
            raise OAuthProviderError("Provider request failed") from exc
        except ValueError as exc:
            raise OAuthProviderError("Provider returned invalid JSON") from exc

        if not isinstance(payload, dict):
            raise OAuthProviderError("Provider returned an invalid response")
        return payload

    def _require_configuration(self) -> None:
        if not self.client_id or not self.client_secret or not self.redirect_uri:
            raise OAuthConfigurationError(
                f"{self.provider_name.title()} OAuth is not configured"
            )

    def _profile(
        self,
        provider_id: object,
        email: object,
        name: object,
    ) -> OAuthProfile:
        if isinstance(provider_id, int):
            provider_id = str(provider_id)
        if (
            not isinstance(provider_id, str)
            or not provider_id
            or not isinstance(email, str)
            or not email
            or "@" not in email
            or len(email) > 320
        ):
            raise OAuthIdentityError("Provider did not return a usable email identity")

        return OAuthProfile(
            provider=self.provider_name,
            provider_id=provider_id,
            email=email.lower(),
            name=name.strip() if isinstance(name, str) and name.strip() else None,
        )

    @abstractmethod
    async def get_profile(self, access_token: str) -> OAuthProfile:
        raise NotImplementedError


class GoogleOAuthProvider(BaseOAuthProvider):
    provider_name = "google"
    authorization_endpoint = "https://accounts.google.com/o/oauth2/v2/auth"
    token_endpoint = "https://oauth2.googleapis.com/token"
    userinfo_endpoint = "https://www.googleapis.com/oauth2/v2/userinfo"
    scope = "openid email profile"
    authorization_scheme = "Bearer"

    async def get_profile(self, access_token: str) -> OAuthProfile:
        payload = await self._get_userinfo(access_token)
        if (
            payload.get("verified_email") is not True
            and payload.get("email_verified") is not True
        ):
            raise OAuthIdentityError("Google account email is not verified")
        return self._profile(
            payload.get("id") or payload.get("sub"),
            payload.get("email"),
            payload.get("name"),
        )


class YandexOAuthProvider(BaseOAuthProvider):
    provider_name = "yandex"
    authorization_endpoint = "https://oauth.yandex.com/authorize"
    token_endpoint = "https://oauth.yandex.com/token"
    userinfo_endpoint = "https://login.yandex.ru/info"
    scope = "login:info,login:email"
    authorization_scheme = "OAuth"

    async def get_profile(self, access_token: str) -> OAuthProfile:
        payload = await self._get_userinfo(
            access_token,
            params={"format": "json"},
        )
        emails = payload.get("emails")
        email = payload.get("default_email")
        if not isinstance(email, str) and isinstance(emails, list):
            email = next((value for value in emails if isinstance(value, str)), None)
        name = (
            payload.get("real_name")
            or payload.get("display_name")
            or payload.get("login")
        )
        return self._profile(payload.get("id"), email, name)
