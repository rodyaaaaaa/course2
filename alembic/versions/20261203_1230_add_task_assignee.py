"""Add task assignee."""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "202612031230"
down_revision: Union[str, None] = "202612031109"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "Tasks",
        sa.Column("assignee", sa.String(), nullable=False, server_default=""),
    )
    op.execute(sa.text("""UPDATE "Tasks"
            SET assignee = COALESCE(
                (SELECT username FROM "Users" WHERE "Users".id = "Tasks".user_id),
                ''
            )"""))


def downgrade() -> None:
    op.drop_column("Tasks", "assignee")
