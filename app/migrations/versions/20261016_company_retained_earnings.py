"""retained earnings configuration

Revision ID: 20261016_company_retained_earnings
Revises: 20261016_company_fiscal_closing
Create Date: 2026-10-16 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261016_company_retained_earnings"
down_revision: str | None = "20261016_company_fiscal_closing"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("company_config") as batch:
        batch.add_column(
            sa.Column(
                "retained_earnings_account_id",
                sa.String(length=36),
                nullable=True,
            )
        )
        batch.create_foreign_key(
            "fk_company_config_retained_earnings",
            "chart_of_accounts",
            ["retained_earnings_account_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch.create_index(
            "ix_company_config_retained_earnings_account_id",
            ["retained_earnings_account_id"],
            unique=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("company_config") as batch:
        batch.drop_index(
            "ix_company_config_retained_earnings_account_id"
        )
        batch.drop_constraint(
            "fk_company_config_retained_earnings", type_="foreignkey"
        )
        batch.drop_column("retained_earnings_account_id")
