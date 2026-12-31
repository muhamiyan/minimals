"""transactions

Revision ID: 20261016_transactions
Revises: 20261016_templates
Create Date: 2026-10-16 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261016_transactions"
down_revision: str | None = "20261016_templates"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table('transaction_sequences',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('sequence_type', sa.String(length=20), nullable=False),
    sa.Column('year', sa.Integer(), nullable=False),
    sa.Column('last_number', sa.Integer(), nullable=False),
    sa.Column('created_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.Column('changed_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('sequence_type', 'year')
    )
    op.create_table('transactions',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('transaction_number', sa.String(length=50), nullable=True),
    sa.Column('transaction_date', sa.Date(), nullable=False),
    sa.Column('journal_template_id', sa.String(length=36), nullable=True),
    sa.Column('project_id', sa.String(length=36), nullable=True),
    sa.Column('amount', sa.Numeric(precision=19, scale=2), nullable=False),
    sa.Column('description', sa.String(length=255), nullable=False),
    sa.Column('reference_number', sa.String(length=50), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('closing_entry', sa.Boolean(), nullable=False),
    sa.Column('status', sa.String(length=20), nullable=False),
    sa.Column('void_reason', sa.String(length=50), nullable=True),
    sa.Column('void_notes', sa.Text(), nullable=True),
    sa.Column('voided_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('voided_by', sa.String(length=36), nullable=True),
    sa.Column('posted_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('posted_by', sa.String(length=36), nullable=True),
    sa.Column('source_document_type', sa.String(length=50), nullable=True),
    sa.Column('source_document_id', sa.String(length=36), nullable=True),
    sa.Column('posted_source_key', sa.String(length=64), nullable=True),
    sa.Column('created_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.Column('changed_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.ForeignKeyConstraint(['journal_template_id'], ['journal_templates.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['posted_by'], ['users.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['voided_by'], ['users.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('posted_source_key', name='uq_transactions_posted_source')
    )
    op.create_table('draft_transactions',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('transaction_id', sa.String(length=36), nullable=True),
    sa.Column('journal_template_id', sa.String(length=36), nullable=True),
    sa.Column('transaction_date', sa.Date(), nullable=True),
    sa.Column('amount', sa.Numeric(precision=19, scale=2), nullable=True),
    sa.Column('description', sa.String(length=255), nullable=True),
    sa.Column('reference_number', sa.String(length=50), nullable=True),
    sa.Column('notes', sa.Text(), nullable=True),
    sa.Column('created_by', sa.String(length=36), nullable=True),
    sa.Column('created_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.Column('changed_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['journal_template_id'], ['journal_templates.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['transaction_id'], ['transactions.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('journal_entries',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('journal_number', sa.String(length=60), nullable=False),
    sa.Column('transaction_id', sa.String(length=36), nullable=False),
    sa.Column('account_id', sa.String(length=36), nullable=False),
    sa.Column('debit_amount', sa.Numeric(precision=19, scale=2), nullable=False),
    sa.Column('credit_amount', sa.Numeric(precision=19, scale=2), nullable=False),
    sa.Column('is_reversal', sa.Boolean(), nullable=False),
    sa.Column('reversed_entry_id', sa.String(length=36), nullable=True),
    sa.Column('created_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.Column('changed_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.CheckConstraint('((debit_amount > 0 AND credit_amount = 0) OR (credit_amount > 0 AND debit_amount = 0))', name='ck_journal_entry_one_side'),
    sa.ForeignKeyConstraint(['account_id'], ['chart_of_accounts.id'], ),
    sa.ForeignKeyConstraint(['reversed_entry_id'], ['journal_entries.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['transaction_id'], ['transactions.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('transaction_account_mappings',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('transaction_id', sa.String(length=36), nullable=False),
    sa.Column('template_line_id', sa.String(length=36), nullable=False),
    sa.Column('account_id', sa.String(length=36), nullable=False),
    sa.Column('created_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.Column('changed_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.ForeignKeyConstraint(['account_id'], ['chart_of_accounts.id'], ),
    sa.ForeignKeyConstraint(['template_line_id'], ['journal_template_lines.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['transaction_id'], ['transactions.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('transaction_id', 'template_line_id')
    )
    op.create_table('transaction_variables',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('transaction_id', sa.String(length=36), nullable=False),
    sa.Column('variable_name', sa.String(length=100), nullable=False),
    sa.Column('variable_value', sa.Numeric(precision=19, scale=2), nullable=False),
    sa.Column('created_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.Column('changed_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.ForeignKeyConstraint(['transaction_id'], ['transactions.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('transaction_id', 'variable_name')
    )
    op.create_index(op.f('ix_transaction_sequences_sequence_type'), 'transaction_sequences', ['sequence_type'], unique=False)
    op.create_index(op.f('ix_transactions_journal_template_id'), 'transactions', ['journal_template_id'], unique=False)
    op.create_index(op.f('ix_transactions_project_id'), 'transactions', ['project_id'], unique=False)
    op.create_index('ix_transactions_source_document', 'transactions', ['source_document_type', 'source_document_id'], unique=False)
    op.create_index(op.f('ix_transactions_status'), 'transactions', ['status'], unique=False)
    op.create_index(op.f('ix_transactions_transaction_date'), 'transactions', ['transaction_date'], unique=False)
    op.create_index(op.f('ix_transactions_transaction_number'), 'transactions', ['transaction_number'], unique=True)
    op.execute(
        "UPDATE transactions SET source_document_type = UPPER(source_document_type) "
        "WHERE source_document_type IS NOT NULL "
        "AND source_document_type <> UPPER(source_document_type)"
    )
    op.create_index(op.f('ix_draft_transactions_journal_template_id'), 'draft_transactions', ['journal_template_id'], unique=False)
    op.create_index(op.f('ix_draft_transactions_transaction_id'), 'draft_transactions', ['transaction_id'], unique=False)
    op.create_index(op.f('ix_journal_entries_account_id'), 'journal_entries', ['account_id'], unique=False)
    op.create_index(op.f('ix_journal_entries_journal_number'), 'journal_entries', ['journal_number'], unique=False)
    op.create_index(op.f('ix_journal_entries_reversed_entry_id'), 'journal_entries', ['reversed_entry_id'], unique=False)
    op.create_index(op.f('ix_journal_entries_transaction_id'), 'journal_entries', ['transaction_id'], unique=False)
    op.create_index(op.f('ix_transaction_account_mappings_account_id'), 'transaction_account_mappings', ['account_id'], unique=False)
    op.create_index(op.f('ix_transaction_account_mappings_template_line_id'), 'transaction_account_mappings', ['template_line_id'], unique=False)
    op.create_index(op.f('ix_transaction_account_mappings_transaction_id'), 'transaction_account_mappings', ['transaction_id'], unique=False)
    op.create_index(op.f('ix_transaction_variables_transaction_id'), 'transaction_variables', ['transaction_id'], unique=False)


def downgrade() -> None:
    op.drop_table("transaction_variables")
    op.drop_table("transaction_account_mappings")
    op.drop_table("journal_entries")
    op.drop_table("draft_transactions")
    op.drop_table("transactions")
    op.drop_table("transaction_sequences")
