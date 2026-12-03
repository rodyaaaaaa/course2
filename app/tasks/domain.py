from dataclasses import dataclass


@dataclass(slots=True)
class Task:
    id: int
    name: str
    category_id: int | None
    assignee: str


class TaskCategoryNotFound(Exception):
    pass
