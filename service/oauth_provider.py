from dataclasses import dataclass
from typing import Literal, Protocol


OAuthProviderName = Literal["google", "yandex"]


@dataclass(frozen=True)
class OAuthProfile:
    provider: OAuthProviderName
    provider_id: str
    email: str
    name: str | None


class OAuthConfigurationError(Exception):
    pass


class OAuthProviderError(Exception):
    pass


class OAuthIdentityError(Exception):
    pass


class OAuthProvider(Protocol):
    provider_name: OAuthProviderName
    redirect_uri: str

    def get_authorization_url(self, state: str) -> str: ...

    async def exchange_code(self, code: str) -> str: ...

    async def get_profile(self, access_token: str) -> OAuthProfile: ...
