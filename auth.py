from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, status

from dependency import get_user_service
from schemas import (
    TokenResponse,
    UserCreateSchema,
    UserLoginSchema,
)
from security import create_access_token
from service.user import (
    IncorrectPassword,
    UserAlreadyExists,
    UserNotFound,
    UserService,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    user_data: Annotated[UserCreateSchema, Body()],
    user_service: Annotated[UserService, Depends(get_user_service)],
) -> TokenResponse:
    try:
        user = user_service.create_user(user_data.username, user_data.password)
    except UserAlreadyExists:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already exists",
        ) from None

    return TokenResponse(
        user_id=user.id,
        access_token=create_access_token({"user_id": user.id}),
    )


@router.post("/login", response_model=TokenResponse)
def login(
    user_data: Annotated[UserLoginSchema, Body()],
    user_service: Annotated[UserService, Depends(get_user_service)],
) -> TokenResponse:
    try:
        user = user_service.login(user_data.username, user_data.password)
    except (UserNotFound, IncorrectPassword):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        ) from None
    return TokenResponse(
        user_id=user.id,
        access_token=create_access_token({"user_id": user.id}),
    )
