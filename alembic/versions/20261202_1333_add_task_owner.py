"""Add optional task owner for per-user task isolation."""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "202612021333"
down_revision: Union[str, None] = "202611301118"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("Tasks", sa.Column("user_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_Tasks_user_id_Users",
        "Tasks",
        "Users",
        ["user_id"],
        ["id"],
    )
    op.create_index("ix_Tasks_user_id", "Tasks", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_Tasks_user_id", table_name="Tasks")
    op.drop_constraint("fk_Tasks_user_id_Users", "Tasks", type_="foreignkey")
    op.drop_column("Tasks", "user_id")
