"""Add Google identity fields to Users.

Revision ID: 202611301107
Revises: 202611301050
Create Date: 2026-11-30 11:07:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "202611301107"
down_revision: Union[str, None] = "202611301050"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "Users",
        "password",
        existing_type=sa.String(length=255),
        nullable=True,
    )
    op.add_column("Users", sa.Column("email", sa.String(length=320), nullable=True))
    op.add_column("Users", sa.Column("google_id", sa.String(length=255), nullable=True))
    op.create_unique_constraint("uq_Users_email", "Users", ["email"])
    op.create_unique_constraint("uq_Users_google_id", "Users", ["google_id"])


def downgrade() -> None:
    bind = op.get_bind()
    google_only_users = bind.execute(
        sa.text('SELECT COUNT(*) FROM "Users" WHERE "password" IS NULL')
    ).scalar_one()
    if google_only_users:
        raise RuntimeError(
            "Cannot downgrade while Google-only users have no password"
        )

    op.drop_constraint("uq_Users_google_id", "Users", type_="unique")
    op.drop_constraint("uq_Users_email", "Users", type_="unique")
    op.drop_column("Users", "google_id")
    op.drop_column("Users", "email")
    op.alter_column(
        "Users",
        "password",
        existing_type=sa.String(length=255),
        nullable=False,
    )
