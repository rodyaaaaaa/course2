from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.tasks.domain import Category, CategoryAlreadyExists, Task, TaskCategoryNotFound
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
    ) -> Task:
        if category_id is not None and await self.db.get(Categories, category_id) is None:
            raise TaskCategoryNotFound

        task = Tasks(user_id=user_id, name=name, category_id=category_id)
        self.db.add(task)
        await self.db.commit()
        await self.db.refresh(task)
        return self._to_entity(task)

    async def update_task_name(self, user_id: int, task_id: int, name: str) -> Task | None:
        result = await self.db.execute(
            update(Tasks)
            .where(Tasks.id == task_id, Tasks.user_id == user_id)
            .values(name=name)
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
        )


class CategoryRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_categories(self) -> list[Category]:
        result = await self.db.scalars(select(Categories).order_by(Categories.name))
        return [self._to_entity(category) for category in result.all()]

    async def create_category(self, name: str) -> Category:
        existing = await self.db.scalar(
            select(Categories).where(func.lower(Categories.name) == name.lower())
        )
        if existing is not None:
            raise CategoryAlreadyExists

        category = Categories(name=name)
        self.db.add(category)
        await self.db.commit()
        await self.db.refresh(category)
        return self._to_entity(category)

    @staticmethod
    def _to_entity(category: Categories) -> Category:
        return Category(id=category.id, name=category.name)
