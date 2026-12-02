from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.tasks.domain import Task
from app.tasks.models import Tasks


class TaskRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_tasks(self) -> list[Task]:
        result = await self.db.scalars(select(Tasks))
        return [self._to_entity(task) for task in result.all()]

    async def get_task(self, task_id: int) -> Task | None:
        task = await self.db.scalar(select(Tasks).where(Tasks.id == task_id))
        return self._to_entity(task) if task is not None else None

    async def create_task(self, name: str, category_id: int | None) -> Task:
        task = Tasks(name=name, category_id=category_id)
        self.db.add(task)
        await self.db.commit()
        await self.db.refresh(task)
        return self._to_entity(task)

    async def update_task_name(self, task_id: int, name: str) -> Task | None:
        result = await self.db.execute(
            update(Tasks).where(Tasks.id == task_id).values(name=name).returning(Tasks)
        )
        task = result.scalar_one_or_none()
        if task is None:
            return None
        await self.db.commit()
        return await self.get_task(task_id)

    async def delete_task(self, task_id: int) -> bool:
        result = await self.db.execute(delete(Tasks).where(Tasks.id == task_id))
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
        )
