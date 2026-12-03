from typing import Protocol

from app.tasks.domain import Task


class TaskRepositoryPort(Protocol):
    async def get_tasks(self, user_id: int) -> list[Task]: ...

    async def get_task(self, user_id: int, task_id: int) -> Task | None: ...

    async def create_task(
        self,
        user_id: int,
        name: str,
        category_id: int | None,
        assignee: str,
    ) -> Task: ...

    async def update_task(
        self,
        user_id: int,
        task_id: int,
        changes: dict[str, str | int | None],
    ) -> Task | None: ...

    async def delete_task(self, user_id: int, task_id: int) -> bool: ...


class TaskCachePort(Protocol):
    async def get_tasks(self, user_id: int) -> list[Task] | None: ...

    async def set_tasks(self, user_id: int, tasks: list[Task]) -> None: ...

    async def clear_tasks(self, user_id: int) -> None: ...
