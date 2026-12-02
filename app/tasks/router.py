from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.tasks.dependencies import get_tasks_service
from app.tasks.schemas import TaskSchema
from app.tasks.service import TaskService
from app.users.dependencies import get_current_user

router = APIRouter(
    prefix="/task",
    tags=["task"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/all")
async def get_tasks(
    task_service: Annotated[TaskService, Depends(get_tasks_service)],
) -> list[TaskSchema]:
    return [TaskSchema.model_validate(task) for task in await task_service.get_tasks()]


@router.post("/")
async def create_task(
    task_schema: TaskSchema,
    task_service: Annotated[TaskService, Depends(get_tasks_service)],
) -> TaskSchema:
    task = await task_service.create_task(
        task_schema.name,
        task_schema.category_id,
    )
    return TaskSchema.model_validate(task)


@router.patch("/{task_id}")
async def update_task(
    task_id: int,
    task_schema: TaskSchema,
    task_service: Annotated[TaskService, Depends(get_tasks_service)],
) -> TaskSchema:
    task = await task_service.update_task_name(task_id, task_schema.name)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
    return TaskSchema.model_validate(task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    task_service: Annotated[TaskService, Depends(get_tasks_service)],
) -> None:
    if not await task_service.delete_task(task_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
