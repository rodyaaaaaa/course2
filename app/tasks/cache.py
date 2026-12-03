import json
from dataclasses import asdict

from redis.asyncio import Redis

from app.tasks.domain import Task


class TaskCache:
    _tasks_key = "tasks:v2"

    def __init__(self, redis_connection: Redis):
        self.redis = redis_connection

    def _key(self, user_id: int) -> str:
        return f"{self._tasks_key}:{user_id}"

    async def get_tasks(self, user_id: int) -> list[Task] | None:
        cached_tasks = await self.redis.get(self._key(user_id))
        if cached_tasks is None:
            return None
        return [Task(**task) for task in json.loads(cached_tasks)]

    async def set_tasks(self, user_id: int, tasks: list[Task]) -> None:
        serialized_tasks = json.dumps([asdict(task) for task in tasks])
        await self.redis.set(self._key(user_id), serialized_tasks)

    async def clear_tasks(self, user_id: int) -> None:
        await self.redis.delete(self._key(user_id))
