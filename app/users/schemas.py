from pydantic import BaseModel, Field


class UserCreateSchema(BaseModel):
    username: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=1024)
    email: str | None = Field(
        default=None,
        max_length=320,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    )


class UserLoginSchema(BaseModel):
    username: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=1024)


class UserResponseSchema(BaseModel):
    user_id: int
    username: str


class TokenResponse(BaseModel):
    user_id: int
    access_token: str
