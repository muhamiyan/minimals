"""transaction currency and exchange rate

Revision ID: 20261017_transactions_currency
Revises: 20261016_company_retained_earnings
Create Date: 2026-10-17 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261017_transactions_currency"
down_revision: str | None = "20261016_company_retained_earnings"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("transactions") as batch:
        batch.add_column(
            sa.Column(
                "currency_code",
                sa.String(length=10),
                nullable=False,
                server_default="IDR",
            )
        )
        batch.add_column(
            sa.Column(
                "exchange_rate",
                sa.Numeric(precision=19, scale=6),
                nullable=False,
                server_default="1",
            )
        )
        batch.add_column(
            sa.Column(
                "base_amount",
                sa.Numeric(precision=19, scale=2),
                nullable=False,
                server_default="0",
            )
        )
        batch.drop_column("closing_entry")
    op.execute("UPDATE transactions SET base_amount = amount")
    bind = op.get_bind()
    row = bind.execute(
        sa.text("SELECT currency_code FROM company_config LIMIT 1")
    ).first()
    if row is not None and row[0]:
        bind.execute(
            sa.text("UPDATE transactions SET currency_code = :code"),
            {"code": row[0]},
        )


def downgrade() -> None:
    with op.batch_alter_table("transactions") as batch:
        batch.add_column(
            sa.Column(
                "closing_entry",
                sa.Boolean(),
                nullable=False,
                server_default="0",
            )
        )
        batch.drop_column("base_amount")
        batch.drop_column("exchange_rate")
        batch.drop_column("currency_code")
