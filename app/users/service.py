import hashlib
import hmac
import secrets
from asyncio import to_thread

from sqlalchemy.exc import IntegrityError

from app.schemas.email import EmailBody
from app.users.email_publisher import EmailPublisher
from app.users.models import User
from app.users.oauth_provider import OAuthProfile
from app.users.repository import UserRepository


class UserAlreadyExists(Exception):
    pass


class UserNotFound(Exception):
    pass


class IncorrectPassword(Exception):
    pass


class OAuthAccountConflict(Exception):
    pass


def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    password_hash = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=2**14,
        r=8,
        p=1,
    )
    return f"scrypt${salt.hex()}${password_hash.hex()}"


def _verify_password(password: str, stored_password: str | None) -> bool:
    if stored_password is None:
        return False

    scheme, salt_hex, expected_hash = stored_password.split("$")
    if scheme != "scrypt":
        return False

    actual_hash = hashlib.scrypt(
        password.encode("utf-8"),
        salt=bytes.fromhex(salt_hex),
        n=2**14,
        r=8,
        p=1,
    ).hex()
    return hmac.compare_digest(actual_hash, expected_hash)


class UserService:
    def __init__(
        self,
        user_repository: UserRepository,
        email_publisher: EmailPublisher,
    ):
        self.user_repository = user_repository
        self.email_publisher = email_publisher

    async def get_user_by_id(self, user_id: int) -> User | None:
        return await self.user_repository.get_user_by_id(user_id)

    async def create_user(
        self,
        username: str,
        password: str,
        email: str | None = None,
    ) -> User:
        if await self.user_repository.get_user_by_username(username) is not None:
            raise UserAlreadyExists
        if (
            email is not None
            and await self.user_repository.get_user_by_email(email) is not None
        ):
            raise UserAlreadyExists

        password_hash = await to_thread(_hash_password, password)
        try:
            user = await self.user_repository.create_user(
                username,
                password_hash,
                email,
            )
        except IntegrityError as exc:
            raise UserAlreadyExists from exc
        if user.email is not None:
            await self.email_publisher.publish(
                EmailBody(
                    subject="Welcome",
                    user_email=user.email,
                    message=f"Welcome, {user.username}!",
                )
            )
        return user

    async def login(self, username: str, password: str) -> User:
        user = await self.user_repository.get_user_by_username(username)
        if user is None:
            raise UserNotFound
        if not await to_thread(_verify_password, password, user.password):
            raise IncorrectPassword

        return user

    async def login_with_oauth(self, profile: OAuthProfile) -> User:
        user = await self.user_repository.get_user_by_oauth_id(
            profile.provider, profile.provider_id
        )
        if user is not None:
            return user

        user = await self.user_repository.get_user_by_email(profile.email)
        if user is not None:
            if getattr(user, f"{profile.provider}_id") is not None:
                raise OAuthAccountConflict
            try:
                return await self.user_repository.link_oauth_account(
                    user,
                    profile.provider,
                    profile.provider_id,
                    profile.name,
                )
            except IntegrityError as exc:
                raise OAuthAccountConflict from exc

        username = profile.email.partition("@")[0][:255]
        if await self.user_repository.get_user_by_username(username) is not None:
            suffix = hashlib.sha256(
                f"{profile.provider}:{profile.provider_id}".encode("utf-8")
            ).hexdigest()[:16]
            username = f"{username[:238]}-{suffix}"

        try:
            return await self.user_repository.create_oauth_user(
                username=username,
                email=profile.email,
                provider=profile.provider,
                provider_id=profile.provider_id,
                display_name=profile.name,
            )
        except IntegrityError as exc:
            raise OAuthAccountConflict from exc
