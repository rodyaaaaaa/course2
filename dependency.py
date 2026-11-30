from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from cache.accessor import get_redis_connection
from database import get_db_session
from repository import TaskRepository, UserRepository
from repository.cache_task import TaskCache
from service.task import TaskService
from service.user import UserService


def get_tasks_repository(db: Session = Depends(get_db_session)) -> TaskRepository:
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


def get_user_repository(db: Session = Depends(get_db_session)) -> UserRepository:
    return UserRepository(db)


def get_user_service(
    user_repository: Annotated[
        UserRepository,
        Depends(get_user_repository),
    ],
) -> UserService:
    return UserService(user_repository)
