"""date format company setting

Revision ID: 20261019_company_date_format
Revises: 20261018_transactions_fiscal_period
Create Date: 2026-10-19 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261019_company_date_format"
down_revision: str | None = "20261018_transactions_fiscal_period"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("company_config") as batch:
        batch.add_column(
            sa.Column(
                "date_format",
                sa.String(length=20),
                nullable=False,
                server_default="dd-mm-yyyy",
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("company_config") as batch:
        batch.drop_column("date_format")
