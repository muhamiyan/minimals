"""company

Revision ID: 20261016_company
Revises: 20261016_coa
Create Date: 2026-10-16 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261016_company"
down_revision: str | None = "20261016_coa"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table('company_config',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('singleton_key', sa.String(length=36), nullable=False),
    sa.Column('company_name', sa.String(length=255), nullable=False),
    sa.Column('address', sa.Text(), nullable=True),
    sa.Column('phone', sa.String(length=64), nullable=True),
    sa.Column('email', sa.String(length=255), nullable=True),
    sa.Column('nitku', sa.String(length=100), nullable=True),
    sa.Column('fiscal_year_start_month', sa.Integer(), nullable=False),
    sa.Column('currency_code', sa.String(length=10), nullable=False),
    sa.Column('money_fraction_digits', sa.Integer(), nullable=False, server_default='2'),
    sa.Column('rounding_mode', sa.String(length=20), nullable=False, server_default='HALF_UP'),
    sa.Column('industry', sa.String(length=100), nullable=True),
    sa.Column('receivable_account_id', sa.String(length=36), nullable=True),
    sa.Column('payable_account_id', sa.String(length=36), nullable=True),
    sa.Column('output_tax_account_id', sa.String(length=36), nullable=True),
    sa.Column('input_tax_account_id', sa.String(length=36), nullable=True),
    sa.Column('default_inventory_account_id', sa.String(length=36), nullable=True),
    sa.Column('default_cogs_account_id', sa.String(length=36), nullable=True),
    sa.Column('default_sales_account_id', sa.String(length=36), nullable=True),
    sa.Column('default_cash_account_id', sa.String(length=36), nullable=True),
    sa.Column('created_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.Column('changed_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.ForeignKeyConstraint(['default_cash_account_id'], ['chart_of_accounts.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['default_cogs_account_id'], ['chart_of_accounts.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['default_inventory_account_id'], ['chart_of_accounts.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['default_sales_account_id'], ['chart_of_accounts.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['input_tax_account_id'], ['chart_of_accounts.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['output_tax_account_id'], ['chart_of_accounts.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['payable_account_id'], ['chart_of_accounts.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['receivable_account_id'], ['chart_of_accounts.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('singleton_key')
    )
    op.create_index(op.f('ix_company_config_default_cash_account_id'), 'company_config', ['default_cash_account_id'], unique=False)
    op.create_index(op.f('ix_company_config_default_cogs_account_id'), 'company_config', ['default_cogs_account_id'], unique=False)
    op.create_index(op.f('ix_company_config_default_inventory_account_id'), 'company_config', ['default_inventory_account_id'], unique=False)
    op.create_index(op.f('ix_company_config_default_sales_account_id'), 'company_config', ['default_sales_account_id'], unique=False)
    op.create_index(op.f('ix_company_config_input_tax_account_id'), 'company_config', ['input_tax_account_id'], unique=False)
    op.create_index(op.f('ix_company_config_output_tax_account_id'), 'company_config', ['output_tax_account_id'], unique=False)
    op.create_index(op.f('ix_company_config_payable_account_id'), 'company_config', ['payable_account_id'], unique=False)
    op.create_index(op.f('ix_company_config_receivable_account_id'), 'company_config', ['receivable_account_id'], unique=False)

    op.create_table('fiscal_periods',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('name', sa.String(length=100), nullable=False),
    sa.Column('start_date', sa.Date(), nullable=False),
    sa.Column('end_date', sa.Date(), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('closed_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('closed_by', sa.String(length=36), nullable=True),
    sa.Column('created_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.Column('changed_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.CheckConstraint("status IN ('OPEN', 'CLOSED')", name='ck_fiscal_periods_status'),
    sa.ForeignKeyConstraint(['closed_by'], ['users.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_fiscal_periods_start_date'), 'fiscal_periods', ['start_date'], unique=False)
    op.create_index(op.f('ix_fiscal_periods_end_date'), 'fiscal_periods', ['end_date'], unique=False)
    op.create_index(op.f('ix_fiscal_periods_status'), 'fiscal_periods', ['status'], unique=False)


def downgrade() -> None:
    op.drop_table("fiscal_periods")
    op.drop_table("company_config")
