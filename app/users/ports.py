from typing import Protocol

from app.users.domain import User
from app.users.oauth_provider import OAuthProviderName


class UserRepositoryPort(Protocol):
    async def get_user_by_username(self, username: str) -> User | None: ...

    async def get_user_by_id(self, user_id: int) -> User | None: ...

    async def get_user_by_email(self, email: str) -> User | None: ...

    async def get_user_by_oauth_id(
        self,
        provider: OAuthProviderName,
        provider_id: str,
    ) -> User | None: ...

    async def create_user(
        self,
        username: str,
        password: str,
        email: str | None = None,
    ) -> User: ...

    async def create_oauth_user(
        self,
        username: str,
        email: str,
        provider: OAuthProviderName,
        provider_id: str,
        display_name: str | None,
    ) -> User: ...

    async def link_oauth_account(
        self,
        user: User,
        provider: OAuthProviderName,
        provider_id: str,
        display_name: str | None,
    ) -> User: ...


class EmailPublisherPort(Protocol):
    async def publish(
        self,
        *,
        subject: str,
        user_email: str,
        message: str,
    ) -> str: ...
