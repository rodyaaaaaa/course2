import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import StaticPool

from app.models import Base
from app.tasks.cache import TaskCache
from app.tasks.domain import Task
from app.tasks.repository import TaskRepository
from app.tasks.service import TaskService
from app.users.models import User as UserModel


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
    owner = UserModel(username="task-owner")
    task_repository.db.add(owner)
    await task_repository.db.commit()
    await task_repository.db.refresh(owner)

    task = await task_repository.create_task(
        user_id=owner.id,
        name="first",
        category_id=None,
        assignee=owner.username,
    )
    assert task.id is not None
    assert len(await task_repository.get_tasks(owner.id)) == 1
    assert (await task_repository.get_task(owner.id, task.id)).name == "first"

    updated = await task_repository.update_task(owner.id, task.id, {"name": "updated"})
    assert updated.name == "updated"

    assert await task_repository.delete_task(owner.id, task.id)
    assert await task_repository.get_task(owner.id, task.id) is None
    assert not await task_repository.delete_task(owner.id, task.id)


@pytest.mark.asyncio
async def test_task_repository_scopes_reads_and_mutations_to_owner(task_repository):
    first_owner = UserModel(username="first-owner")
    second_owner = UserModel(username="second-owner")
    task_repository.db.add_all([first_owner, second_owner])
    await task_repository.db.commit()
    await task_repository.db.refresh(first_owner)
    await task_repository.db.refresh(second_owner)
    first_owner_id = first_owner.id
    second_owner_id = second_owner.id

    first_task = await task_repository.create_task(
        first_owner_id,
        "private",
        None,
        first_owner.username,
    )
    second_task = await task_repository.create_task(
        second_owner_id,
        "private",
        None,
        second_owner.username,
    )

    assert await task_repository.get_tasks(first_owner_id) == [first_task]
    assert await task_repository.get_tasks(second_owner_id) == [second_task]
    assert await task_repository.get_task(second_owner_id, first_task.id) is None
    assert (
        await task_repository.update_task(
            second_owner_id,
            first_task.id,
            {"name": "changed"},
        )
        is None
    )
    assert not await task_repository.delete_task(second_owner_id, first_task.id)
    assert (await task_repository.get_task(first_owner_id, first_task.id)).name == "private"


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
    tasks = [Task(id=1, name="first", category_id=None, assignee="alice")]

    assert await cache.get_tasks(1) is None
    await cache.set_tasks(1, tasks)
    assert await cache.get_tasks(1) == tasks
    assert await cache.get_tasks(2) is None


@pytest.mark.asyncio
async def test_task_service_invalidates_cached_tasks_after_mutations(
    task_repository,
):
    redis = MemoryRedis()
    task_cache = TaskCache(redis)
    task_service = TaskService(task_repository, task_cache)

    assert await task_service.get_tasks(7) == []
    assert "tasks:v2:7" in redis.values

    created = await task_service.create_task(7, "first", None, "alice")
    assert created.name == "first"
    assert "tasks:v2:7" not in redis.values

    assert [task.name for task in await task_service.get_tasks(7)] == ["first"]
    updated = await task_service.update_task(7, created.id, {"name": "updated"})
    assert updated is not None
    assert "tasks:v2:7" not in redis.values

    assert await task_service.delete_task(7, created.id)
    assert "tasks:v2:7" not in redis.values
