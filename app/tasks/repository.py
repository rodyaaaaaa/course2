from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.tasks.domain import Task, TaskCategoryNotFound
from app.tasks.models import Categories, Tasks


class TaskRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_tasks(self, user_id: int) -> list[Task]:
        result = await self.db.scalars(select(Tasks).where(Tasks.user_id == user_id))
        return [self._to_entity(task) for task in result.all()]

    async def get_task(self, user_id: int, task_id: int) -> Task | None:
        task = await self.db.scalar(
            select(Tasks).where(Tasks.id == task_id, Tasks.user_id == user_id)
        )
        return self._to_entity(task) if task is not None else None

    async def create_task(
        self,
        user_id: int,
        name: str,
        category_id: int | None,
        assignee: str,
    ) -> Task:
        if category_id is not None and await self.db.get(Categories, category_id) is None:
            raise TaskCategoryNotFound

        task = Tasks(user_id=user_id, name=name, category_id=category_id, assignee=assignee)
        self.db.add(task)
        await self.db.commit()
        await self.db.refresh(task)
        return self._to_entity(task)

    async def update_task(
        self,
        user_id: int,
        task_id: int,
        changes: dict[str, str | int | None],
    ) -> Task | None:
        category_id = changes.get("category_id")
        if "category_id" in changes and category_id is not None:
            if await self.db.get(Categories, category_id) is None:
                raise TaskCategoryNotFound

        result = await self.db.execute(
            update(Tasks)
            .where(Tasks.id == task_id, Tasks.user_id == user_id)
            .values(**changes)
            .returning(Tasks)
        )
        task = result.scalar_one_or_none()
        if task is None:
            return None
        await self.db.commit()
        return await self.get_task(user_id, task_id)

    async def delete_task(self, user_id: int, task_id: int) -> bool:
        result = await self.db.execute(
            delete(Tasks).where(Tasks.id == task_id, Tasks.user_id == user_id)
        )
        if result.rowcount == 0:
            await self.db.rollback()
            return False
        await self.db.commit()
        return True

    @staticmethod
    def _to_entity(task: Tasks) -> Task:
        return Task(
            id=task.id,
            name=task.name,
            category_id=task.category_id,
            assignee=task.assignee,
        )
