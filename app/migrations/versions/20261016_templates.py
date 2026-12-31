"""templates

Revision ID: 20261016_templates
Revises: 20261016_company
Create Date: 2026-10-16 00:00:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261016_templates"
down_revision: str | None = "20261016_company"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table('journal_templates',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('name', sa.String(length=255), nullable=False),
    sa.Column('category', sa.String(length=20), nullable=False),
    sa.Column('cash_flow_category', sa.String(length=20), nullable=True),
    sa.Column('template_type', sa.String(length=20), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('is_system', sa.Boolean(), nullable=False),
    sa.Column('active', sa.Boolean(), nullable=False),
    sa.Column('version', sa.Integer(), nullable=False),
    sa.Column('usage_count', sa.Integer(), nullable=False),
    sa.Column('last_used_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('semantic_description', sa.Text(), nullable=True),
    sa.Column('keywords', sa.JSON(), nullable=False),
    sa.Column('example_merchants', sa.JSON(), nullable=False),
    sa.Column('typical_amount_min', sa.Numeric(precision=19, scale=2), nullable=True),
    sa.Column('typical_amount_max', sa.Numeric(precision=19, scale=2), nullable=True),
    sa.Column('merchant_patterns', sa.JSON(), nullable=False),
    sa.Column('created_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.Column('changed_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('journal_template_lines',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('template_id', sa.String(length=36), nullable=False),
    sa.Column('line_order', sa.Integer(), nullable=False),
    sa.Column('position', sa.String(length=10), nullable=False),
    sa.Column('formula', sa.String(length=255), nullable=False),
    sa.Column('description', sa.Text(), nullable=True),
    sa.Column('account_id', sa.String(length=36), nullable=True),
    sa.Column('account_hint', sa.String(length=50), nullable=True),
    sa.Column('created_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.Column('changed_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.ForeignKeyConstraint(['account_id'], ['chart_of_accounts.id'], ondelete='SET NULL'),
    sa.ForeignKeyConstraint(['template_id'], ['journal_templates.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('template_id', 'line_order')
    )
    op.create_table('journal_template_tags',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('template_id', sa.String(length=36), nullable=False),
    sa.Column('tag', sa.String(length=64), nullable=False),
    sa.Column('created_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.ForeignKeyConstraint(['template_id'], ['journal_templates.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('template_id', 'tag')
    )
    op.create_table('user_template_preferences',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('user_id', sa.String(length=36), nullable=False),
    sa.Column('template_id', sa.String(length=36), nullable=False),
    sa.Column('is_favorite', sa.Boolean(), nullable=False),
    sa.Column('use_count', sa.Integer(), nullable=False),
    sa.Column('last_used_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('created_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.Column('changed_on', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    sa.ForeignKeyConstraint(['template_id'], ['journal_templates.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', 'template_id')
    )
    op.create_index(op.f('ix_journal_templates_name'), 'journal_templates', ['name'], unique=True)
    op.create_index(op.f('ix_journal_template_lines_account_id'), 'journal_template_lines', ['account_id'], unique=False)
    op.create_index(op.f('ix_journal_template_lines_template_id'), 'journal_template_lines', ['template_id'], unique=False)
    op.create_index(op.f('ix_journal_template_tags_template_id'), 'journal_template_tags', ['template_id'], unique=False)
    op.create_index(op.f('ix_user_template_preferences_template_id'), 'user_template_preferences', ['template_id'], unique=False)
    op.create_index(op.f('ix_user_template_preferences_user_id'), 'user_template_preferences', ['user_id'], unique=False)


def downgrade() -> None:
    op.drop_table("user_template_preferences")
    op.drop_table("journal_template_tags")
    op.drop_table("journal_template_lines")
    op.drop_table("journal_templates")
