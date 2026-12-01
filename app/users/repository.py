from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.users.models import User


class UserRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_by_username(self, username: str) -> User | None:
        return await self.db.scalar(select(User).where(User.username == username))

    async def get_user_by_id(self, user_id: int) -> User | None:
        return await self.db.get(User, user_id)

    async def get_user_by_email(self, email: str) -> User | None:
        return await self.db.scalar(select(User).where(User.email == email))

    async def get_user_by_oauth_id(
        self,
        provider: str,
        provider_id: str,
    ) -> User | None:
        identity_field = self._identity_field(provider)
        return await self.db.scalar(
            select(User).where(getattr(User, identity_field) == provider_id)
        )

    async def create_user(
        self,
        username: str,
        password: str,
        email: str | None = None,
    ) -> User:
        user = User(username=username, password=password, email=email)
        self.db.add(user)
        try:
            await self.db.commit()
        except IntegrityError:
            await self.db.rollback()
            raise
        await self.db.refresh(user)
        return user

    async def create_oauth_user(
        self,
        username: str,
        email: str,
        provider: str,
        provider_id: str,
        display_name: str | None,
    ) -> User:
        user = User(
            username=username,
            email=email,
            display_name=display_name,
            password=None,
            **{self._identity_field(provider): provider_id},
        )
        self.db.add(user)
        try:
            await self.db.commit()
        except IntegrityError:
            await self.db.rollback()
            raise
        await self.db.refresh(user)
        return user

    async def link_oauth_account(
        self,
        user: User,
        provider: str,
        provider_id: str,
        display_name: str | None,
    ) -> User:
        setattr(user, self._identity_field(provider), provider_id)
        if user.display_name is None and display_name is not None:
            user.display_name = display_name
        try:
            await self.db.commit()
        except IntegrityError:
            await self.db.rollback()
            raise
        await self.db.refresh(user)
        return user

    @staticmethod
    def _identity_field(provider: str) -> str:
        fields = {"google": "google_id", "yandex": "yandex_id"}
        try:
            return fields[provider]
        except KeyError as exc:
            raise ValueError(f"Unsupported OAuth provider: {provider}") from exc
