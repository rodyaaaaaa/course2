import json

from redis.asyncio import Redis

from app.tasks.schemas import TaskSchema


class TaskCache:
    _tasks_key = "tasks"

    def __init__(self, redis_connection: Redis):
        self.redis = redis_connection

    async def get_tasks(self) -> list[TaskSchema] | None:
        cached_tasks = await self.redis.get(self._tasks_key)
        if cached_tasks is None:
            return None
        return [
            TaskSchema.model_validate(task)
            for task in json.loads(cached_tasks)
        ]

    async def set_tasks(self, tasks: list[TaskSchema]) -> None:
        serialized_tasks = json.dumps(
            [task.model_dump(mode="json") for task in tasks]
        )
        await self.redis.set(self._tasks_key, serialized_tasks)

    async def clear_tasks(self) -> None:
        await self.redis.delete(self._tasks_key)
