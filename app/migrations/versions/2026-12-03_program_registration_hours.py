"""program registration hours

Revision ID: 20261203_program_registration_hours
Revises: 20261203_program_registration_url
Create Date: 2026-12-03 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261203_program_registration_hours"
down_revision: str | None = "20261203_program_registration_url"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "programs",
        sa.Column("registration_hours", sa.String(length=500), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("programs", "registration_hours")
