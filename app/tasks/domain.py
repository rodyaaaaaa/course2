from dataclasses import dataclass


@dataclass(slots=True)
class Task:
    id: int
    name: str
    category_id: int | None


@dataclass(slots=True)
class Category:
    id: int
    name: str


class CategoryAlreadyExists(Exception):
    pass


class TaskCategoryNotFound(Exception):
    pass
