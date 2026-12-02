import json
from dataclasses import asdict

from redis.asyncio import Redis

from app.tasks.domain import Task


class TaskCache:
    _tasks_key = "tasks"

    def __init__(self, redis_connection: Redis):
        self.redis = redis_connection

    async def get_tasks(self) -> list[Task] | None:
        cached_tasks = await self.redis.get(self._tasks_key)
        if cached_tasks is None:
            return None
        return [Task(**task) for task in json.loads(cached_tasks)]

    async def set_tasks(self, tasks: list[Task]) -> None:
        serialized_tasks = json.dumps([asdict(task) for task in tasks])
        await self.redis.set(self._tasks_key, serialized_tasks)

    async def clear_tasks(self) -> None:
        await self.redis.delete(self._tasks_key)
