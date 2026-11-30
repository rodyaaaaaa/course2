from repository import TaskRepository
from repository.cache_task import TaskCache
from schemas import TaskSchema


class TaskService:
    def __init__(self, task_repository: TaskRepository, task_cache: TaskCache):
        self.task_repository = task_repository
        self.task_cache = task_cache

    def get_tasks(self) -> list[TaskSchema]:
        cached_tasks = self.task_cache.get_tasks()
        if cached_tasks is not None:
            return cached_tasks

        tasks = [
            TaskSchema.model_validate(task)
            for task in self.task_repository.get_tasks()
        ]
        self.task_cache.set_tasks(tasks)
        return tasks
