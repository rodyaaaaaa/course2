from pydantic import BaseModel, Field


class EmailBody(BaseModel):
    subject: str = Field(min_length=1, max_length=255)
    user_email: str = Field(
        max_length=320,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    )
    message: str = Field(min_length=1)
