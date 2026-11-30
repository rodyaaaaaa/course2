from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from cache.accessor import get_redis_connection
from database import get_db_session
from repository import TaskRepository
from repository.cache_task import TaskCache
from service.task import TaskService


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
