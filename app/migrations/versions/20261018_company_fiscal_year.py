"""company fiscal year requirement

Revision ID: 20261018_company_fiscal_year
Revises: 20261017_transactions_currency
Create Date: 2026-10-18 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261018_company_fiscal_year"
down_revision: str | None = "20261017_transactions_currency"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("company_config") as batch:
        batch.add_column(
            sa.Column(
                "fiscal_year_required",
                sa.Boolean(),
                nullable=False,
                server_default="0",
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("company_config") as batch:
        batch.drop_column("fiscal_year_required")
