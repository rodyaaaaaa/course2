from __future__ import annotations

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from models import Tasks
from schemas import TaskSchema
from .user import UserRepository


class TaskRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_tasks(self) -> list[Tasks]:
        return list(self.db.scalars(select(Tasks)).all())

    def get_task(self, task_id: int) -> Tasks | None:
        return self.db.scalar(select(Tasks).where(Tasks.id == task_id))

    def create_task(self, task_schema: TaskSchema) -> Tasks:
        task = Tasks(
            name=task_schema.name,
            category_id=task_schema.category_id,
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def update_task_name(self, task_id: int, name: str) -> Tasks | None:
        result = self.db.execute(
            update(Tasks)
            .where(Tasks.id == task_id)
            .values(name=name)
            .returning(Tasks)
        )
        task = result.scalar_one_or_none()
        if task is None:
            return None
        self.db.commit()
        return self.get_task(task_id)

    def delete_task(self, task_id: int) -> bool:
        result = self.db.execute(delete(Tasks).where(Tasks.id == task_id))
        if result.rowcount == 0:
            self.db.rollback()
            return False
        self.db.commit()
        return True


__all__ = ["TaskRepository", "UserRepository"]
