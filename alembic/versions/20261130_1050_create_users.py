"""Create Users table.

Revision ID: 202611301050
Revises: 202611300948
Create Date: 2026-11-30 10:50:00
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "202611301050"
down_revision: Union[str, None] = "202611300948"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "Users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("username", sa.String(length=255), nullable=False),
        sa.Column("password", sa.String(length=255), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("username"),
    )


def downgrade() -> None:
    op.drop_table("Users")
