from typing import Protocol

from app.tasks.domain import Category, Task


class CategoryRepositoryPort(Protocol):
    async def get_categories(self) -> list[Category]: ...

    async def create_category(self, name: str) -> Category: ...


class TaskRepositoryPort(Protocol):
    async def get_tasks(self, user_id: int) -> list[Task]: ...

    async def create_task(
        self,
        user_id: int,
        name: str,
        category_id: int | None,
    ) -> Task: ...

    async def update_task_name(
        self,
        user_id: int,
        task_id: int,
        name: str,
    ) -> Task | None: ...

    async def delete_task(self, user_id: int, task_id: int) -> bool: ...


class TaskCachePort(Protocol):
    async def get_tasks(self, user_id: int) -> list[Task] | None: ...

    async def set_tasks(self, user_id: int, tasks: list[Task]) -> None: ...

    async def clear_tasks(self, user_id: int) -> None: ...
