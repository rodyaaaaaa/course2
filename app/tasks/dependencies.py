from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.tasks.cache import TaskCache
from app.tasks.repository import TaskRepository
from app.tasks.service import TaskService
from infrastructure.cache import get_redis_connection
from infrastructure.database import get_db_session


def get_tasks_repository(
    db: AsyncSession = Depends(get_db_session),
) -> TaskRepository:
    return TaskRepository(db)


def get_tasks_cache() -> TaskCache:
    return TaskCache(get_redis_connection())


def get_tasks_service(
    task_repository: Annotated[
        TaskRepository,
        Depends(get_tasks_repository),
    ],
    task_cache: Annotated[
        TaskCache,
        Depends(get_tasks_cache),
    ],
) -> TaskService:
    return TaskService(task_repository, task_cache)
