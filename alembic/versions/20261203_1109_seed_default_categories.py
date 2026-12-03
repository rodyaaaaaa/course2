"""Seed the default task categories."""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "202612031109"
down_revision: Union[str, None] = "202612021333"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    for category_id, name in ((1, "Work"), (2, "Personal")):
        op.execute(
            sa.text(
                'INSERT INTO "Categories" (id, name) '
                "SELECT :id, :name "
                'WHERE NOT EXISTS (SELECT 1 FROM "Categories" WHERE id = :id)'
            ).bindparams(id=category_id, name=name)
        )

    if op.get_bind().dialect.name == "postgresql":
        op.execute(
            sa.text(
                """SELECT setval(
                    pg_get_serial_sequence('"Categories"', 'id'),
                    (SELECT MAX(id) FROM "Categories")
                )"""
            )
        )


def downgrade() -> None:
    op.execute(
        sa.text(
            'DELETE FROM "Categories" WHERE (id = 1 AND name = :work) '
            "OR (id = 2 AND name = :personal)"
        ).bindparams(work="Work", personal="Personal")
    )
