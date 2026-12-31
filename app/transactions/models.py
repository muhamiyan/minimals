"""Transactions domain models — journal transaction engine."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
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


class Transaction(db.Model):
    __tablename__ = "transactions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    transaction_number: Mapped[str | None] = mapped_column(
        String(50), unique=True, nullable=True, index=True
    )
    transaction_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    journal_template_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("journal_templates.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    project_id: Mapped[str | None] = mapped_column(
        String(36), nullable=True, index=True
    )
    fiscal_period_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("fiscal_periods.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    amount: Mapped[Decimal] = mapped_column(
        Numeric(19, 2), nullable=False, default=0
    )
    currency_code: Mapped[str] = mapped_column(
        String(10), nullable=False, default="IDR", server_default="IDR"
    )
    exchange_rate: Mapped[Decimal] = mapped_column(
        Numeric(19, 6), nullable=False, default=1, server_default="1"
    )
    base_amount: Mapped[Decimal] = mapped_column(
        Numeric(19, 2), nullable=False, default=0, server_default="0"
    )
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    reference_number: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="DRAFT", index=True)
    void_reason: Mapped[str | None] = mapped_column(String(50), nullable=True)
    void_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    voided_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    voided_by: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    posted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    posted_by: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    source_document_type: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )
    source_document_id: Mapped[str | None] = mapped_column(
        String(36), nullable=True
    )
    posted_source_key: Mapped[str | None] = mapped_column(
        String(64), nullable=True
    )
    created_on: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    changed_on: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
        onupdate=func.now(),
    )

    entries = relationship(
        "JournalEntry",
        back_populates="transaction",
        cascade="all, delete-orphan",
        order_by="JournalEntry.journal_number",
        lazy="joined",
    )
    mappings = relationship(
        "TransactionAccountMapping",
        back_populates="transaction",
        cascade="all, delete-orphan",
        lazy="joined",
    )
    variables = relationship(
        "TransactionVariable",
        back_populates="transaction",
        cascade="all, delete-orphan",
        lazy="joined",
    )
    template = relationship("JournalTemplate")
    closing_period = relationship(
        "FiscalPeriod",
        foreign_keys="FiscalPeriod.closing_transaction_id",
        uselist=False,
        lazy="selectin",
        viewonly=True,
    )

    __table_args__ = (
        Index(
            "ix_transactions_source_document",
            "source_document_type",
            "source_document_id",
        ),
        UniqueConstraint(
            "posted_source_key",
            name="uq_transactions_posted_source",
        ),
    )


class JournalEntry(db.Model):
    __tablename__ = "journal_entries"
    __table_args__ = (
        CheckConstraint(
            "((debit_amount > 0 AND credit_amount = 0) "
            "OR (credit_amount > 0 AND debit_amount = 0))",
            name="ck_journal_entry_one_side",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    journal_number: Mapped[str] = mapped_column(
        String(60), nullable=False, index=True
    )
    transaction_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("transactions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    account_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("chart_of_accounts.id"),
        nullable=False,
        index=True,
    )
    debit_amount: Mapped[Decimal] = mapped_column(
        Numeric(19, 2), nullable=False, default=0
    )
    credit_amount: Mapped[Decimal] = mapped_column(
        Numeric(19, 2), nullable=False, default=0
    )
    is_reversal: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    reversed_entry_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("journal_entries.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    created_on: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    changed_on: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
        onupdate=func.now(),
    )

    transaction = relationship("Transaction", back_populates="entries")
    account = relationship("ChartOfAccount")


class TransactionAccountMapping(db.Model):
    __tablename__ = "transaction_account_mappings"
    __table_args__ = (UniqueConstraint("transaction_id", "template_line_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    transaction_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("transactions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    template_line_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("journal_template_lines.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    account_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("chart_of_accounts.id"),
        nullable=False,
        index=True,
    )
    created_on: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    changed_on: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
        onupdate=func.now(),
    )

    transaction = relationship("Transaction", back_populates="mappings")
    account = relationship("ChartOfAccount", lazy="joined")


class TransactionVariable(db.Model):
    __tablename__ = "transaction_variables"
    __table_args__ = (UniqueConstraint("transaction_id", "variable_name"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    transaction_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("transactions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    variable_name: Mapped[str] = mapped_column(String(100), nullable=False)
    variable_value: Mapped[Decimal] = mapped_column(
        Numeric(19, 2), nullable=False
    )
    created_on: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    changed_on: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
        onupdate=func.now(),
    )

    transaction = relationship("Transaction", back_populates="variables")


class TransactionSequence(db.Model):
    __tablename__ = "transaction_sequences"
    __table_args__ = (UniqueConstraint("sequence_type", "year"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    sequence_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    last_number: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    created_on: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    changed_on: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
        onupdate=func.now(),
    )


class DraftTransaction(db.Model):
    __tablename__ = "draft_transactions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    transaction_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("transactions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    journal_template_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("journal_templates.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    transaction_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(19, 2), nullable=True)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    reference_number: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_on: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    changed_on: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
        onupdate=func.now(),
    )


__all__ = [
    "DraftTransaction",
    "JournalEntry",
    "Transaction",
    "TransactionAccountMapping",
    "TransactionSequence",
    "TransactionVariable",
]
