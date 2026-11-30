from pydantic import BaseModel, Field


class TaskSchema(BaseModel):
    id: int | None = None
    name: str
    category_id: int | None = None

    model_config = {"from_attributes": True}


class UserCreateSchema(BaseModel):
    username: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=1024)


class UserLoginSchema(BaseModel):
    username: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=1024)


class UserResponseSchema(BaseModel):
    user_id: int
    username: str


class TokenResponse(BaseModel):
    user_id: int
    access_token: str
