from dataclasses import dataclass


@dataclass(slots=True)
class Task:
    id: int
    name: str
    category_id: int | None


class TaskCategoryNotFound(Exception):
    pass
