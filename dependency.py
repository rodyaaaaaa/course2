from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from cache.accessor import get_redis_connection
from database import get_db_session
from repository import TaskRepository, UserRepository
from repository.cache_task import TaskCache
from service.oauth import OAuthService
from service.oauth_providers import GoogleOAuthProvider, YandexOAuthProvider
from service.task import TaskService
from service.user import UserService
from settings import settings


def get_tasks_repository(
    db: AsyncSession = Depends(get_db_session),
) -> TaskRepository:
    return TaskRepository(db)


def get_tasks_cache_repository() -> TaskCache:
    return TaskCache(get_redis_connection())


def get_tasks_service(
    task_repository: Annotated[
        TaskRepository,
        Depends(get_tasks_repository),
    ],
    task_cache: Annotated[
        TaskCache,
        Depends(get_tasks_cache_repository),
    ],
) -> TaskService:
    return TaskService(task_repository, task_cache)


def get_user_repository(
    db: AsyncSession = Depends(get_db_session),
) -> UserRepository:
    return UserRepository(db)


def get_user_service(
    user_repository: Annotated[
        UserRepository,
        Depends(get_user_repository),
    ],
) -> UserService:
    return UserService(user_repository)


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
