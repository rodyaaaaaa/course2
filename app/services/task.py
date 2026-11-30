from app.repositories import TaskRepository
from app.repositories.task_cache import TaskCache
from app.schemas import TaskSchema


class TaskService:
    def __init__(self, task_repository: TaskRepository, task_cache: TaskCache):
        self.task_repository = task_repository
        self.task_cache = task_cache

    async def get_tasks(self) -> list[TaskSchema]:
        cached_tasks = await self.task_cache.get_tasks()
        if cached_tasks is not None:
            return cached_tasks

        tasks = [
            TaskSchema.model_validate(task)
            for task in await self.task_repository.get_tasks()
        ]
        await self.task_cache.set_tasks(tasks)
        return tasks

    async def create_task(
        self,
        name: str,
        category_id: int | None,
    ) -> TaskSchema:
        task = await self.task_repository.create_task(name, category_id)
        await self.task_cache.clear_tasks()
        return TaskSchema.model_validate(task)

    async def update_task_name(
        self,
        task_id: int,
        name: str,
    ) -> TaskSchema | None:
        task = await self.task_repository.update_task_name(task_id, name)
        if task is None:
            return None
        await self.task_cache.clear_tasks()
        return TaskSchema.model_validate(task)

    async def delete_task(self, task_id: int) -> bool:
        deleted = await self.task_repository.delete_task(task_id)
        if deleted:
            await self.task_cache.clear_tasks()
        return deleted
