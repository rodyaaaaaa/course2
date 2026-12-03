from pydantic import BaseModel


class TaskSchema(BaseModel):
    id: int | None = None
    name: str
    category_id: int | None = None

    model_config = {"from_attributes": True}
