from datetime import datetime, timedelta, timezone
from typing import Annotated, Any

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies.email import get_email_publisher
from app.users.email_publisher import EmailPublisher
from app.users.models import User
from app.users.oauth import OAuthService
from app.users.oauth_providers import GoogleOAuthProvider, YandexOAuthProvider
from app.users.repository import UserRepository
from app.users.service import UserService
from app.settings import settings
from infrastructure.database import get_db_session

bearer_scheme = HTTPBearer(auto_error=False)


def get_user_repository(
    db: AsyncSession = Depends(get_db_session),
) -> UserRepository:
    return UserRepository(db)


def get_user_service(
    user_repository: Annotated[
        UserRepository,
        Depends(get_user_repository),
    ],
    email_publisher: Annotated[
        EmailPublisher,
        Depends(get_email_publisher),
    ],
) -> UserService:
    return UserService(user_repository, email_publisher)


def get_google_oauth_service(
    user_service: Annotated[
        UserService,
        Depends(get_user_service),
    ],
) -> OAuthService:
    provider = GoogleOAuthProvider(
        settings.google_client_id,
        settings.google_client_secret,
        settings.google_redirect_uri,
    )
    return OAuthService(provider, user_service)


def get_yandex_oauth_service(
    user_service: Annotated[
        UserService,
        Depends(get_user_service),
    ],
) -> OAuthService:
    provider = YandexOAuthProvider(
        settings.yandex_client_id,
        settings.yandex_client_secret,
        settings.yandex_redirect_uri,
    )
    return OAuthService(provider, user_service)


def create_access_token(data: dict[str, Any]) -> str:
    payload = data.copy()
    payload["exp"] = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    return jwt.decode(
        token,
        settings.secret_key,
        algorithms=[settings.algorithm],
    )


async def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
    user_service: Annotated[
        UserService,
        Depends(get_user_service),
    ],
) -> User:
    if credentials is None:
        raise _unauthorized()

    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.PyJWTError:
        raise _unauthorized() from None

    user_id = payload.get("user_id")
    if type(user_id) is not int:
        raise _unauthorized()

    user = await user_service.get_user_by_id(user_id)
    if user is None:
        raise _unauthorized()
    return user


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
