from pydantic import BaseModel, EmailStr, Field


class UserCreateSchema(BaseModel):
    username: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=1024)
    email: EmailStr | None = None


class UserLoginSchema(BaseModel):
    username: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=1024)


class UserResponseSchema(BaseModel):
    user_id: int
    username: str


class TokenResponse(BaseModel):
    user_id: int
    access_token: str
