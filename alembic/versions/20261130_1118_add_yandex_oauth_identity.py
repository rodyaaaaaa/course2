"""Add Yandex OAuth identity fields to Users.

Revision ID: 202611301118
Revises: 202611301107
Create Date: 2026-11-30 11:18:00
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "202611301118"
down_revision: Union[str, None] = "202611301107"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "Users",
        sa.Column("display_name", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "Users",
        sa.Column("yandex_id", sa.String(length=255), nullable=True),
    )
    op.create_unique_constraint("uq_Users_yandex_id", "Users", ["yandex_id"])


def downgrade() -> None:
    op.drop_constraint("uq_Users_yandex_id", "Users", type_="unique")
    op.drop_column("Users", "yandex_id")
    op.drop_column("Users", "display_name")
