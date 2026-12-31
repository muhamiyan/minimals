"""tax

Revision ID: 20261016_tax
Revises: 20261016_transactions
Create Date: 2026-10-16 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261016_tax"
down_revision: str | None = "20261016_transactions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table('tax_transaction_details',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('transaction_id', sa.String(length=36), nullable=False),
    sa.Column('tax_type', sa.String(length=20), nullable=False),
    sa.Column('account_id', sa.String(length=36), nullable=True),
    sa.Column('transaction_date', sa.Date(), nullable=False),
    sa.Column('base_amount', sa.Numeric(precision=19, scale=2), nullable=False),
    sa.Column('tax_amount', sa.Numeric(precision=19, scale=2), nullable=False),
    sa.Column('created_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.CheckConstraint("tax_type IN ('PPN_OUTPUT', 'PPN_INPUT')", name='ck_tax_details_type'),
    sa.ForeignKeyConstraint(['account_id'], ['chart_of_accounts.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['transaction_id'], ['transactions.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_tax_transaction_details_transaction_id'), 'tax_transaction_details', ['transaction_id'], unique=False)
    op.create_index(op.f('ix_tax_transaction_details_tax_type'), 'tax_transaction_details', ['tax_type'], unique=False)
    op.create_index(op.f('ix_tax_transaction_details_account_id'), 'tax_transaction_details', ['account_id'], unique=False)
    op.create_index(op.f('ix_tax_transaction_details_transaction_date'), 'tax_transaction_details', ['transaction_date'], unique=False)


def downgrade() -> None:
    op.drop_table("tax_transaction_details")
