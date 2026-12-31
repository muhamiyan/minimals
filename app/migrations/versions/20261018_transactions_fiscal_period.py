"""transaction fiscal period link

Revision ID: 20261018_transactions_fiscal_period
Revises: 20261018_company_fiscal_year
Create Date: 2026-10-18 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261018_transactions_fiscal_period"
down_revision: str | None = "20261018_company_fiscal_year"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("transactions") as batch:
        batch.add_column(
            sa.Column(
                "fiscal_period_id",
                sa.String(length=36),
                nullable=True,
            )
        )
        batch.create_foreign_key(
            "fk_transactions_fiscal_period",
            "fiscal_periods",
            ["fiscal_period_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch.create_index(
            "ix_transactions_fiscal_period_id",
            ["fiscal_period_id"],
            unique=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("transactions") as batch:
        batch.drop_index("ix_transactions_fiscal_period_id")
        batch.drop_constraint(
            "fk_transactions_fiscal_period", type_="foreignkey"
        )
        batch.drop_column("fiscal_period_id")
