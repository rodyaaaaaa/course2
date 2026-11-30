import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import StaticPool

from models import Base
from repository import TaskRepository
from repository.cache_task import TaskCache
from schemas import TaskSchema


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
        TaskSchema(name="first", category_id=None)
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


@pytest.mark.asyncio
async def test_task_cache_awaits_async_redis_operations():
    redis = MemoryRedis()
    cache = TaskCache(redis)
    tasks = [TaskSchema(id=1, name="first", category_id=None)]

    assert await cache.get_tasks() is None
    await cache.set_tasks(tasks)
    assert await cache.get_tasks() == tasks
