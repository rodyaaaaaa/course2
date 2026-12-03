from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.tasks.cache import TaskCache
from app.tasks.repository import CategoryRepository, TaskRepository
from app.tasks.service import CategoryService, TaskService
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


def get_category_repository(
    db: AsyncSession = Depends(get_db_session),
) -> CategoryRepository:
    return CategoryRepository(db)


def get_category_service(
    category_repository: Annotated[CategoryRepository, Depends(get_category_repository)],
) -> CategoryService:
    return CategoryService(category_repository)
