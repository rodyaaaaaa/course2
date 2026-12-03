from pydantic import BaseModel


class TaskSchema(BaseModel):
    id: int
    name: str
    category_id: int | None
    assignee: str

    model_config = {"from_attributes": True}


class TaskCreateSchema(BaseModel):
    name: str
    category_id: int | None = None


class TaskPatchSchema(BaseModel):
    name: str | None = None
    category_id: int | None = None
