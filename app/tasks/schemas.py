from typing import Annotated

from pydantic import BaseModel, StringConstraints


class TaskSchema(BaseModel):
    id: int | None = None
    name: str
    category_id: int | None = None

    model_config = {"from_attributes": True}


CategoryName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]


class CategorySchema(BaseModel):
    id: int | None = None
    name: CategoryName

    model_config = {"from_attributes": True}
