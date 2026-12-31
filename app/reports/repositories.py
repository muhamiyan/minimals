"""Reports domain repositories — consolidated GL and P&L aggregates (read-only)."""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import and_, case, func, or_, true

from app.coa.models import ChartOfAccount
from app.company.models import FiscalPeriod
from app.transactions.models import JournalEntry, Transaction
from framework.extensions import db

ZERO = Decimal("0")
PERIOD_TYPES = ("REVENUE", "EXPENSE")


def _ref_type_filter(ref_type: str):
    code = (ref_type or "").strip().upper()
    if code == "MANUAL_JOURNAL":
        return Transaction.journal_template_id.is_(None)
    if code == "TRANSACTION":
        return (Transaction.source_document_type.is_(None)) & (
            Transaction.journal_template_id.isnot(None)
        )
    return Transaction.source_document_type == code


def _apply_ledger_filters(
    query,
    *,
    from_date: date | None = None,
    to_date: date | None = None,
    account_ids: set[str] | None = None,
    account_types: tuple[str, ...] | None = None,
    ref_type: str | None = None,
    ref_name: str | None = None,
    include_cancelled: bool = False,
    exclude_closing: bool = False,
):
    statuses = ("POSTED", "VOID") if include_cancelled else ("POSTED",)
    query = query.filter(Transaction.status.in_(statuses))
    if from_date is not None:
        query = query.filter(Transaction.transaction_date >= from_date)
    if to_date is not None:
        query = query.filter(Transaction.transaction_date <= to_date)
    if account_ids is not None:
        query = query.filter(JournalEntry.account_id.in_(account_ids))
    if account_types:
        query = query.filter(ChartOfAccount.account_type.in_(account_types))
    if ref_type:
        query = query.filter(_ref_type_filter(ref_type))
    if ref_name:
        query = query.filter(
            or_(
                Transaction.transaction_number == ref_name,
                Transaction.reference_number == ref_name,
            )
        )
    if exclude_closing:
        query = query.filter(
            ~Transaction.id.in_(
                db.session.query(FiscalPeriod.closing_transaction_id).filter(
                    FiscalPeriod.closing_transaction_id.isnot(None)
                )
            )
        )
    return query


class GlReportRepository:
    """Aggregate journal queries for the GL + P&L reports."""

    def list_accounts(self) -> list[ChartOfAccount]:
        rows = db.session.query(ChartOfAccount).order_by(
            ChartOfAccount.account_code
        )
        return list(rows.all())

    def opening_balances(
        self, from_date: date | None
    ) -> dict[str, Decimal]:
        """Opening balance per account: accumulated (debit - credit) before the period."""
        if from_date is None:
            return {}
        rows = (
            db.session.query(
                JournalEntry.account_id,
                func.sum(
                    JournalEntry.debit_amount - JournalEntry.credit_amount
                ),
            )
            .join(Transaction, Transaction.id == JournalEntry.transaction_id)
            .filter(
                Transaction.status.in_(("POSTED", "VOID")),
                Transaction.transaction_date < from_date,
            )
            .group_by(JournalEntry.account_id)
            .all()
        )
        return {account_id: total or ZERO for account_id, total in rows}

    def period_movements(
        self, from_date: date | None, to_date: date
    ) -> dict[str, tuple[Decimal, Decimal]]:
        """Debit/credit movements per account inside the period (posted + void)."""
        filters: list[Any] = [
            Transaction.status.in_(("POSTED", "VOID")),
            Transaction.transaction_date <= to_date,
        ]
        if from_date is not None:
            filters.append(Transaction.transaction_date >= from_date)
        rows = (
            db.session.query(
                JournalEntry.account_id,
                func.sum(JournalEntry.debit_amount),
                func.sum(JournalEntry.credit_amount),
            )
            .join(Transaction, Transaction.id == JournalEntry.transaction_id)
            .filter(*filters)
            .group_by(JournalEntry.account_id)
            .all()
        )
        return {
            account_id: (debit or ZERO, credit or ZERO)
            for account_id, debit, credit in rows
        }

    def profit_loss_rows(
        self, from_date: date | None, to_date: date
    ) -> list[tuple[ChartOfAccount, Decimal]]:
        """Sum (credit - debit) per revenue/expense account inside the period."""
        filters: list[Any] = [
            Transaction.status.in_(("POSTED", "VOID")),
            ~Transaction.id.in_(
                db.session.query(FiscalPeriod.closing_transaction_id).filter(
                    FiscalPeriod.closing_transaction_id.isnot(None)
                )
            ),
            ChartOfAccount.account_type.in_(PERIOD_TYPES),
            Transaction.transaction_date <= to_date,
        ]
        if from_date is not None:
            filters.append(Transaction.transaction_date >= from_date)
        rows = (
            db.session.query(
                ChartOfAccount,
                func.sum(
                    JournalEntry.credit_amount - JournalEntry.debit_amount
                ),
            )
            .join(JournalEntry, JournalEntry.account_id == ChartOfAccount.id)
            .join(Transaction, Transaction.id == JournalEntry.transaction_id)
            .filter(*filters)
            .group_by(ChartOfAccount)
            .all()
        )
        return [(account, total or ZERO) for account, total in rows]

    def ledger_entries(
        self,
        *,
        from_date: date | None = None,
        to_date: date | None = None,
        account_ids: set[str] | None = None,
        ref_type: str | None = None,
        ref_name: str | None = None,
        include_cancelled: bool = False,
    ) -> list[tuple[JournalEntry, Transaction, ChartOfAccount]]:
        query = (
            db.session.query(JournalEntry, Transaction, ChartOfAccount)
            .join(Transaction, Transaction.id == JournalEntry.transaction_id)
            .join(ChartOfAccount, ChartOfAccount.id == JournalEntry.account_id)
        )
        query = _apply_ledger_filters(
            query,
            from_date=from_date,
            to_date=to_date,
            account_ids=account_ids,
            ref_type=ref_type,
            ref_name=ref_name,
            include_cancelled=include_cancelled,
        )
        return list(
            query.order_by(
                Transaction.transaction_date.asc(),
                Transaction.created_on.asc(),
                Transaction.id.asc(),
                JournalEntry.journal_number.asc(),
                JournalEntry.id.asc(),
            ).all()
        )

    def account_sums(
        self,
        *,
        from_date: date | None = None,
        to_date: date | None = None,
        account_types: tuple[str, ...] | None = None,
        account_ids: set[str] | None = None,
        ref_type: str | None = None,
        ref_name: str | None = None,
        include_cancelled: bool = False,
        exclude_closing: bool = False,
    ) -> dict[str, tuple[Decimal, Decimal]]:
        query = (
            db.session.query(
                JournalEntry.account_id,
                func.coalesce(func.sum(JournalEntry.debit_amount), 0),
                func.coalesce(func.sum(JournalEntry.credit_amount), 0),
            )
            .join(Transaction, Transaction.id == JournalEntry.transaction_id)
            .join(ChartOfAccount, ChartOfAccount.id == JournalEntry.account_id)
        )
        query = _apply_ledger_filters(
            query,
            from_date=from_date,
            to_date=to_date,
            account_ids=account_ids,
            account_types=account_types,
            ref_type=ref_type,
            ref_name=ref_name,
            include_cancelled=include_cancelled,
            exclude_closing=exclude_closing,
        )
        rows = query.group_by(JournalEntry.account_id).all()
        return {
            account_id: (Decimal(str(debit or 0)), Decimal(str(credit or 0)))
            for account_id, debit, credit in rows
        }

    def account_sums_by_periods(
        self,
        periods: list[tuple[date | None, date | None]],
        *,
        account_types: tuple[str, ...] | None = None,
        exclude_closing: bool = False,
        include_cancelled: bool = True,
        chunk_size: int = 25,
    ) -> list[dict[str, tuple[Decimal, Decimal]]]:
        results: list[dict[str, tuple[Decimal, Decimal]]] = [
            {} for _ in periods
        ]
        if not periods:
            return results
        for offset in range(0, len(periods), chunk_size):
            chunk = periods[offset : offset + chunk_size]
            columns: list[Any] = [JournalEntry.account_id]
            for index, (from_date, to_date) in enumerate(chunk):
                conditions = []
                if from_date is not None:
                    conditions.append(
                        Transaction.transaction_date >= from_date
                    )
                if to_date is not None:
                    conditions.append(
                        Transaction.transaction_date <= to_date
                    )
                condition = (
                    and_(*conditions) if conditions else true()
                )
                columns.append(
                    func.coalesce(
                        func.sum(
                            case(
                                (condition, JournalEntry.debit_amount),
                                else_=0,
                            )
                        ),
                        0,
                    )
                )
                columns.append(
                    func.coalesce(
                        func.sum(
                            case(
                                (condition, JournalEntry.credit_amount),
                                else_=0,
                            )
                        ),
                        0,
                    )
                )
            query = (
                db.session.query(*columns)
                .join(
                    Transaction,
                    Transaction.id == JournalEntry.transaction_id,
                )
                .join(
                    ChartOfAccount,
                    ChartOfAccount.id == JournalEntry.account_id,
                )
            )
            query = _apply_ledger_filters(
                query,
                account_types=account_types,
                include_cancelled=include_cancelled,
                exclude_closing=exclude_closing,
            )
            rows = query.group_by(JournalEntry.account_id).all()
            for row in rows:
                account_id = row[0]
                for index in range(len(chunk)):
                    debit = row[1 + index * 2] or 0
                    credit = row[2 + index * 2] or 0
                    results[offset + index][account_id] = (
                        Decimal(str(debit)),
                        Decimal(str(credit)),
                    )
        return results

    def transaction_references(self):
        return (
            db.session.query(
                Transaction.transaction_number,
                Transaction.reference_number,
                Transaction.source_document_type,
                Transaction.journal_template_id,
            )
            .filter(
                Transaction.status.in_(("POSTED", "VOID")),
                Transaction.transaction_number.isnot(None),
            )
            .order_by(
                Transaction.transaction_date.desc(),
                Transaction.id.desc(),
            )
            .all()
        )


__all__ = ["GlReportRepository"]
