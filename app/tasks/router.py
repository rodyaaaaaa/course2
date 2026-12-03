from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.tasks.dependencies import get_tasks_service
from app.tasks.domain import TaskCategoryNotFound
from app.tasks.schemas import TaskSchema
from app.tasks.service import TaskService
from app.users.dependencies import get_current_user
from app.users.domain import User

router = APIRouter(
    prefix="/task",
    tags=["task"],
)


@router.get("/all")
async def get_tasks(
    current_user: Annotated[User, Depends(get_current_user)],
    task_service: Annotated[TaskService, Depends(get_tasks_service)],
) -> list[TaskSchema]:
    return [
        TaskSchema.model_validate(task) for task in await task_service.get_tasks(current_user.id)
    ]


@router.post("/")
async def create_task(
    current_user: Annotated[User, Depends(get_current_user)],
    task_schema: TaskSchema,
    task_service: Annotated[TaskService, Depends(get_tasks_service)],
) -> TaskSchema:
    try:
        task = await task_service.create_task(
            current_user.id,
            task_schema.name,
            task_schema.category_id,
        )
    except TaskCategoryNotFound:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Category not found",
        ) from None
    return TaskSchema.model_validate(task)


@router.patch("/{task_id}")
async def update_task(
    current_user: Annotated[User, Depends(get_current_user)],
    task_id: int,
    task_schema: TaskSchema,
    task_service: Annotated[TaskService, Depends(get_tasks_service)],
) -> TaskSchema:
    task = await task_service.update_task_name(
        current_user.id,
        task_id,
        task_schema.name,
    )
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
    return TaskSchema.model_validate(task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    current_user: Annotated[User, Depends(get_current_user)],
    task_id: int,
    task_service: Annotated[TaskService, Depends(get_tasks_service)],
) -> None:
    if not await task_service.delete_task(current_user.id, task_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )
