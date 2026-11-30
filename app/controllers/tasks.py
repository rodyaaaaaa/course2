from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.dependencies.auth import get_current_user
from app.dependencies.services import get_tasks_service
from app.models import User
from app.schemas import TaskSchema
from app.services.task import TaskService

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
    task_service: Annotated[TaskService, Depends(get_tasks_service)],
) -> TaskSchema:
    return await task_service.create_task(
        task_schema.name,
        task_schema.category_id,
    )


@router.patch("/{task_id}")
async def update_task(
    task_id: int,
    task_schema: TaskSchema,
    current_user: Annotated[User, Depends(get_current_user)],
    task_service: Annotated[TaskService, Depends(get_tasks_service)],
) -> TaskSchema:
    task = await task_service.update_task_name(task_id, task_schema.name)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    current_user: Annotated[User, Depends(get_current_user)],
    task_service: Annotated[TaskService, Depends(get_tasks_service)],
) -> None:
    if not await task_service.delete_task(task_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")