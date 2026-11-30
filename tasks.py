from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from dependency import get_tasks_repository, get_tasks_service
from models import User
from repository import TaskRepository
from security import get_current_user
from schemas import TaskSchema
from service.task import TaskService

router = APIRouter(prefix="/task", tags=["task"])


@router.get("/all")
async def get_tasks(
    current_user: Annotated[User, Depends(get_current_user)],
    task_service: Annotated[TaskService, Depends(get_tasks_service)],
) -> list[TaskSchema]:
    return await task_service.get_tasks()


@router.post("/")
async def create_task(
    task_schema: TaskSchema,
    current_user: Annotated[User, Depends(get_current_user)],
    task_repository: Annotated[
        TaskRepository,
        Depends(get_tasks_repository),
    ],
) -> TaskSchema:
    task = await task_repository.create_task(task_schema)
    return TaskSchema.model_validate(task)


@router.patch("/{task_id}")
async def update_task(
    task_id: int,
    task_schema: TaskSchema,
    current_user: Annotated[User, Depends(get_current_user)],
    task_repository: Annotated[
        TaskRepository,
        Depends(get_tasks_repository),
    ],
) -> TaskSchema:
    task = await task_repository.update_task_name(task_id, task_schema.name)
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return TaskSchema.model_validate(task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    task_repository: Annotated[
        TaskRepository,
        Depends(get_tasks_repository),
    ],
) -> None:
    if not await task_repository.delete_task(task_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")