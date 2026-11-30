from __future__ import annotations

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from models import Tasks
from schemas import TaskSchema
from .user import UserRepository


class TaskRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_tasks(self) -> list[Tasks]:
        result = await self.db.scalars(select(Tasks))
        return list(result.all())

    async def get_task(self, task_id: int) -> Tasks | None:
        return await self.db.scalar(select(Tasks).where(Tasks.id == task_id))

    async def create_task(self, task_schema: TaskSchema) -> Tasks:
        task = Tasks(
            name=task_schema.name,
            category_id=task_schema.category_id,
        )
        self.db.add(task)
        await self.db.commit()
        await self.db.refresh(task)
        return task

    async def update_task_name(self, task_id: int, name: str) -> Tasks | None:
        result = await self.db.execute(
            update(Tasks)
            .where(Tasks.id == task_id)
            .values(name=name)
            .returning(Tasks)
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


__all__ = ["TaskRepository", "UserRepository"]
