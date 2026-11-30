import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import StaticPool

from app.models import Base
from app.repositories import TaskRepository
from app.repositories.task_cache import TaskCache
from app.schemas import TaskSchema
from app.services.task import TaskService


@pytest_asyncio.fixture
async def task_repository():
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
    )
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async with AsyncSession(engine, expire_on_commit=False) as db:
        yield TaskRepository(db)

    await engine.dispose()


@pytest.mark.asyncio
async def test_task_repository_async_crud(task_repository):
    task = await task_repository.create_task(
        name="first",
        category_id=None,
    )
    assert task.id is not None
    assert len(await task_repository.get_tasks()) == 1
    assert (await task_repository.get_task(task.id)).name == "first"

    updated = await task_repository.update_task_name(task.id, "updated")
    assert updated.name == "updated"

    assert await task_repository.delete_task(task.id)
    assert await task_repository.get_task(task.id) is None
    assert not await task_repository.delete_task(task.id)


class MemoryRedis:
    def __init__(self):
        self.values = {}

    async def get(self, key):
        return self.values.get(key)

    async def set(self, key, value):
        self.values[key] = value

    async def delete(self, key):
        self.values.pop(key, None)


@pytest.mark.asyncio
async def test_task_cache_awaits_async_redis_operations():
    redis = MemoryRedis()
    cache = TaskCache(redis)
    tasks = [TaskSchema(id=1, name="first", category_id=None)]

    assert await cache.get_tasks() is None
    await cache.set_tasks(tasks)
    assert await cache.get_tasks() == tasks


@pytest.mark.asyncio
async def test_task_service_invalidates_cached_tasks_after_mutations(
    task_repository,
):
    redis = MemoryRedis()
    task_cache = TaskCache(redis)
    task_service = TaskService(task_repository, task_cache)

    assert await task_service.get_tasks() == []
    assert "tasks" in redis.values

    created = await task_service.create_task("first", None)
    assert created.name == "first"
    assert "tasks" not in redis.values

    assert [task.name for task in await task_service.get_tasks()] == ["first"]
    updated = await task_service.update_task_name(created.id, "updated")
    assert updated is not None
    assert "tasks" not in redis.values

    assert await task_service.delete_task(created.id)
    assert "tasks" not in redis.values
