"""fiscal period closing entry link

Revision ID: 20261016_company_fiscal_closing
Revises: 20261016_tax
Create Date: 2026-10-16 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261016_company_fiscal_closing"
down_revision: str | None = "20261016_tax"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("fiscal_periods") as batch:
        batch.add_column(
            sa.Column(
                "closing_transaction_id",
                sa.String(length=36),
                nullable=True,
            )
        )
        batch.create_foreign_key(
            "fk_fiscal_periods_closing_transaction",
            "transactions",
            ["closing_transaction_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch.create_index(
            "ix_fiscal_periods_closing_transaction_id",
            ["closing_transaction_id"],
            unique=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("fiscal_periods") as batch:
        batch.drop_index(
            "ix_fiscal_periods_closing_transaction_id"
        )
        batch.drop_constraint(
            "fk_fiscal_periods_closing_transaction", type_="foreignkey"
        )
        batch.drop_column("closing_transaction_id")
