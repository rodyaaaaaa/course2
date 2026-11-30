from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from dependency import get_tasks_repository, get_tasks_service
from repository import TaskRepository
from schemas import TaskSchema
from service.task import TaskService

router = APIRouter(prefix="/task", tags=["task"])


@router.get("/all")
def get_tasks(
    task_service: Annotated[TaskService, Depends(get_tasks_service)],
) -> list[TaskSchema]:
    return task_service.get_tasks()


@router.post("/")
def create_task(
    task_schema: TaskSchema,
    task_repository: Annotated[
        TaskRepository,
        Depends(get_tasks_repository),
    ],
) -> TaskSchema:
    return TaskSchema.model_validate(task_repository.create_task(task_schema))


@router.patch("/{task_id}")
def update_task(
    task_id: int,
    task_schema: TaskSchema,
    task_repository: Annotated[
        TaskRepository,
        Depends(get_tasks_repository),
    ],
) -> TaskSchema:
    task = task_repository.update_task_name(task_id, task_schema.name)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return TaskSchema.model_validate(task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    task_repository: Annotated[
        TaskRepository,
        Depends(get_tasks_repository),
    ],
) -> None:
    if not task_repository.delete_task(task_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")