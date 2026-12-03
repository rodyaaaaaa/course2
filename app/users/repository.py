from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.users.domain import OAuthAccountConflict, User, UserAlreadyExists, UserNotFound
from app.users.models import User as UserModel
from app.users.oauth_provider import OAuthProviderName


class UserRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_by_username(self, username: str) -> User | None:
        record = await self.db.scalar(select(UserModel).where(UserModel.username == username))
        return self._to_entity(record) if record is not None else None

    async def get_user_by_id(self, user_id: int) -> User | None:
        record = await self.db.get(UserModel, user_id)
        return self._to_entity(record) if record is not None else None

    async def get_user_by_email(self, email: str) -> User | None:
        record = await self.db.scalar(select(UserModel).where(UserModel.email == email))
        return self._to_entity(record) if record is not None else None

    async def get_user_by_oauth_id(
        self,
        provider: OAuthProviderName,
        provider_id: str,
    ) -> User | None:
        identity_field = self._identity_field(provider)
        record = await self.db.scalar(
            select(UserModel).where(getattr(UserModel, identity_field) == provider_id)
        )
        return self._to_entity(record) if record is not None else None

    async def create_user(
        self,
        username: str,
        password: str,
        email: str | None = None,
    ) -> User:
        record = UserModel(username=username, password=password, email=email)
        self.db.add(record)
        try:
            await self.db.commit()
        except IntegrityError as exc:
            await self.db.rollback()
            raise UserAlreadyExists from exc
        await self.db.refresh(record)
        return self._to_entity(record)

    async def create_oauth_user(
        self,
        username: str,
        email: str,
        provider: OAuthProviderName,
        provider_id: str,
        display_name: str | None,
    ) -> User:
        record = UserModel(
            username=username,
            email=email,
            display_name=display_name,
            password=None,
            **{self._identity_field(provider): provider_id},
        )
        self.db.add(record)
        try:
            await self.db.commit()
        except IntegrityError as exc:
            await self.db.rollback()
            raise OAuthAccountConflict from exc
        await self.db.refresh(record)
        return self._to_entity(record)

    async def link_oauth_account(
        self,
        user: User,
        provider: OAuthProviderName,
        provider_id: str,
        display_name: str | None,
    ) -> User:
        record = await self.db.get(UserModel, user.id)
        if record is None:
            raise UserNotFound
        setattr(record, self._identity_field(provider), provider_id)
        if record.display_name is None and display_name is not None:
            record.display_name = display_name
        try:
            await self.db.commit()
        except IntegrityError as exc:
            await self.db.rollback()
            raise OAuthAccountConflict from exc
        await self.db.refresh(record)
        return self._to_entity(record)

    @staticmethod
    def _to_entity(record: UserModel) -> User:
        return User(
            id=record.id,
            username=record.username,
            password=record.password,
            email=record.email,
            display_name=record.display_name,
            google_id=record.google_id,
            yandex_id=record.yandex_id,
        )

    @staticmethod
    def _identity_field(provider: OAuthProviderName) -> str:
        fields = {"google": "google_id", "yandex": "yandex_id"}
        try:
            return fields[provider]
        except KeyError as exc:
            raise ValueError(f"Unsupported OAuth provider: {provider}") from exc
