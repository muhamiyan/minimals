"""Templates domain models — JournalTemplate, lines, tags, user preferences."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from framework.extensions import db
from framework.infra.uuid7 import uuid7


def _uuid() -> str:
    return uuid7()


class JournalTemplate(db.Model):
    __tablename__ = "journal_templates"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(20), nullable=False)
    cash_flow_category: Mapped[str | None] = mapped_column(String(20), nullable=True)
    template_type: Mapped[str] = mapped_column(String(20), nullable=False, default="SIMPLE")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_system: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    usage_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    semantic_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    keywords: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    example_merchants: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    typical_amount_min: Mapped[Decimal | None] = mapped_column(Numeric(19, 2), nullable=True)
    typical_amount_max: Mapped[Decimal | None] = mapped_column(Numeric(19, 2), nullable=True)
    merchant_patterns: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    created_on: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    changed_on: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
        onupdate=func.now(),
    )

    lines = relationship(
        "JournalTemplateLine",
        backref="template",
        cascade="all, delete-orphan",
        order_by="JournalTemplateLine.line_order",
        lazy="joined",
    )
    tags = relationship(
        "JournalTemplateTag",
        backref="template",
        cascade="all, delete-orphan",
        lazy="joined",
    )


class JournalTemplateLine(db.Model):
    __tablename__ = "journal_template_lines"
    __table_args__ = (UniqueConstraint("template_id", "line_order"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    template_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("journal_templates.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    line_order: Mapped[int] = mapped_column(Integer, nullable=False)
    position: Mapped[str] = mapped_column(String(10), nullable=False)
    formula: Mapped[str] = mapped_column(String(255), nullable=False, default="amount")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    account_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("chart_of_accounts.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    account_hint: Mapped[str | None] = mapped_column(String(50), nullable=True)
    created_on: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    changed_on: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
        onupdate=func.now(),
    )


class JournalTemplateTag(db.Model):
    __tablename__ = "journal_template_tags"
    __table_args__ = (UniqueConstraint("template_id", "tag"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    template_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("journal_templates.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    tag: Mapped[str] = mapped_column(String(64), nullable=False)
    created_on: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class UserTemplatePreference(db.Model):
    __tablename__ = "user_template_preferences"
    __table_args__ = (UniqueConstraint("user_id", "template_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    template_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("journal_templates.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    is_favorite: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    use_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_on: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    changed_on: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
        onupdate=func.now(),
    )


__all__ = [
    "JournalTemplate",
    "JournalTemplateLine",
    "JournalTemplateTag",
    "UserTemplatePreference",
]
