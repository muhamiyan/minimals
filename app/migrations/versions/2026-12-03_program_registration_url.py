"""program registration url

Revision ID: 20261203_program_registration_url
Revises: 20261126_scholarship
Create Date: 2026-12-03 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261203_program_registration_url"
down_revision: str | None = "20261126_scholarship"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "programs",
        sa.Column("registration_url", sa.String(length=500), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("programs", "registration_url")
