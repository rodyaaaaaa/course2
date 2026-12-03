from app.tasks.domain import Category, Task
from app.tasks.ports import CategoryRepositoryPort, TaskCachePort, TaskRepositoryPort


class CategoryService:
    def __init__(self, category_repository: CategoryRepositoryPort):
        self.category_repository = category_repository

    async def get_categories(self) -> list[Category]:
        return await self.category_repository.get_categories()

    async def create_category(self, name: str) -> Category:
        return await self.category_repository.create_category(name)


class TaskService:
    def __init__(self, task_repository: TaskRepositoryPort, task_cache: TaskCachePort):
        self.task_repository = task_repository
        self.task_cache = task_cache

    async def get_tasks(self, user_id: int) -> list[Task]:
        cached_tasks = await self.task_cache.get_tasks(user_id)
        if cached_tasks is not None:
            return cached_tasks

        tasks = await self.task_repository.get_tasks(user_id)
        await self.task_cache.set_tasks(user_id, tasks)
        return tasks

    async def create_task(
        self,
        user_id: int,
        name: str,
        category_id: int | None,
    ) -> Task:
        task = await self.task_repository.create_task(user_id, name, category_id)
        await self.task_cache.clear_tasks(user_id)
        return task

    async def update_task_name(
        self,
        user_id: int,
        task_id: int,
        name: str,
    ) -> Task | None:
        task = await self.task_repository.update_task_name(user_id, task_id, name)
        if task is None:
            return None
        await self.task_cache.clear_tasks(user_id)
        return task

    async def delete_task(self, user_id: int, task_id: int) -> bool:
        deleted = await self.task_repository.delete_task(user_id, task_id)
        if deleted:
            await self.task_cache.clear_tasks(user_id)
        return deleted
