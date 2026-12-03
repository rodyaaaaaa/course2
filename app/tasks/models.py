from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Categories(Base):
    __tablename__ = "Categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)


class Tasks(Base):
    __tablename__ = "Tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("Users.id", name="fk_Tasks_user_id_Users"),
        nullable=True,
        index=True,
    )
    assignee: Mapped[str] = mapped_column(String, nullable=False, default="", server_default="")
    category_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("Categories.id"),
        nullable=True,
    )
