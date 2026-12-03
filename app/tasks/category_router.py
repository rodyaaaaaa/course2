from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.tasks.dependencies import get_category_service
from app.tasks.domain import CategoryAlreadyExists
from app.tasks.schemas import CategorySchema
from app.tasks.service import CategoryService
from app.users.dependencies import get_current_user
from app.users.domain import User

router = APIRouter(prefix="/category", tags=["category"])


@router.get("/all")
async def get_categories(
    _: Annotated[User, Depends(get_current_user)],
    category_service: Annotated[CategoryService, Depends(get_category_service)],
) -> list[CategorySchema]:
    return [
        CategorySchema.model_validate(category)
        for category in await category_service.get_categories()
    ]


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_category(
    _: Annotated[User, Depends(get_current_user)],
    category_schema: CategorySchema,
    category_service: Annotated[CategoryService, Depends(get_category_service)],
) -> CategorySchema:
    try:
        category = await category_service.create_category(category_schema.name)
    except CategoryAlreadyExists:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Category already exists",
        ) from None
    return CategorySchema.model_validate(category)
