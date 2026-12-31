"""Reports domain presenters — GL and P&L output."""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from framework.base.presenter import PresenterBase, money_str


class GlAccountOut(PresenterBase):
    account_code: str = PresenterBase.field(alias="accountCode")
    account_name: str = PresenterBase.field(alias="accountName")
    account_type: str = PresenterBase.field(alias="accountType")
    normal_balance: str = PresenterBase.field(alias="normalBalance")
    is_header: bool = PresenterBase.field(alias="isHeader")
    opening_balance: str = PresenterBase.field(alias="openingBalance")
    debit_amount: str = PresenterBase.field(alias="debitAmount")
    credit_amount: str = PresenterBase.field(alias="creditAmount")
    closing_balance: str = PresenterBase.field(alias="closingBalance")


class GlReportOut(PresenterBase):
    from_date: str | None = PresenterBase.field(alias="fromDate")
    to_date: str = PresenterBase.field(alias="toDate")
    items: list[GlAccountOut]


class ProfitLossLineOut(PresenterBase):
    account_code: str = PresenterBase.field(alias="accountCode")
    account_name: str = PresenterBase.field(alias="accountName")
    amount: str


class ProfitLossOut(PresenterBase):
    from_date: str | None = PresenterBase.field(alias="fromDate")
    to_date: str = PresenterBase.field(alias="toDate")
    revenue: str
    expenses: str
    net_profit: str = PresenterBase.field(alias="netProfit")
    revenue_details: list[ProfitLossLineOut] = PresenterBase.field(
        alias="revenueDetails"
    )
    expense_details: list[ProfitLossLineOut] = PresenterBase.field(
        alias="expenseDetails"
    )


def _money(value: Any) -> str:
    if value is None:
        return "0"
    if isinstance(value, Decimal):
        return money_str(value)
    return str(value)


def _optional_money(value: Any) -> str | None:
    if value is None:
        return None
    return _money(value)


class GeneralLedgerRowOut(PresenterBase):
    type: str
    index: int | None = None
    account_id: str | None = PresenterBase.field(default=None, alias="accountId")
    account_code: str | None = PresenterBase.field(default=None, alias="accountCode")
    account_name: str | None = PresenterBase.field(default=None, alias="accountName")
    group_label: str | None = PresenterBase.field(default=None, alias="groupLabel")
    date: str | None = None
    debit: str = "0"
    credit: str = "0"
    balance: str = "0"
    ref_name: str | None = PresenterBase.field(default=None, alias="refName")
    ref_type: str | None = PresenterBase.field(default=None, alias="refType")
    transaction_id: str | None = PresenterBase.field(
        default=None, alias="transactionId"
    )
    description: str | None = None
    is_cancelled: bool = PresenterBase.field(default=False, alias="isCancelled")

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> GeneralLedgerRowOut:
        return cls(
            type=row.get("type", "entry"),
            index=row.get("index"),
            account_id=row.get("account_id"),
            account_code=row.get("account_code"),
            account_name=row.get("account_name"),
            group_label=row.get("group_label"),
            date=row.get("date"),
            debit=_money(row.get("debit")),
            credit=_money(row.get("credit")),
            balance=_money(row.get("balance")),
            ref_name=row.get("ref_name"),
            ref_type=row.get("ref_type"),
            transaction_id=row.get("transaction_id"),
            description=row.get("description"),
            is_cancelled=bool(row.get("is_cancelled")),
        )


class GeneralLedgerOut(PresenterBase):
    from_date: str = PresenterBase.field(alias="fromDate")
    to_date: str = PresenterBase.field(alias="toDate")
    group_by: str = PresenterBase.field(default="none", alias="groupBy")
    ascending: bool = False
    entry_count: int = PresenterBase.field(default=0, alias="entryCount")
    rows: list[GeneralLedgerRowOut]


class TransactionRefOut(PresenterBase):
    value: str
    label: str
    ref_type: str = PresenterBase.field(alias="refType")


class FilterOptionsOut(PresenterBase):
    ref_types: list[str] = PresenterBase.field(alias="refTypes")
    ref_names: list[TransactionRefOut] = PresenterBase.field(alias="refNames")


class StatementPeriodOut(PresenterBase):
    key: str
    from_date: str = PresenterBase.field(alias="fromDate")
    to_date: str = PresenterBase.field(alias="toDate")


class StatementRowOut(PresenterBase):
    type: str
    account_id: str | None = PresenterBase.field(default=None, alias="accountId")
    account_code: str | None = PresenterBase.field(default=None, alias="accountCode")
    account_name: str | None = PresenterBase.field(default=None, alias="accountName")
    account_type: str | None = PresenterBase.field(default=None, alias="accountType")
    indent: int = 0
    is_group: bool = PresenterBase.field(default=False, alias="isGroup")
    values: list[str | None]

    @classmethod
    def from_row(cls, row: dict[str, Any]) -> StatementRowOut:
        values = [
            _optional_money(value)
            for value in row.get("values", [])
        ]
        return cls(
            type=row.get("type", "account"),
            account_id=row.get("account_id"),
            account_code=row.get("account_code"),
            account_name=row.get("account_name"),
            account_type=row.get("account_type"),
            indent=row.get("indent", 0),
            is_group=bool(row.get("is_group")),
            values=values,
        )


class StatementReportOut(PresenterBase):
    from_date: str = PresenterBase.field(alias="fromDate")
    to_date: str = PresenterBase.field(alias="toDate")
    periods: list[StatementPeriodOut]
    rows: list[StatementRowOut]


class TrialBalanceOut(PresenterBase):
    from_date: str = PresenterBase.field(alias="fromDate")
    to_date: str = PresenterBase.field(alias="toDate")
    rows: list[StatementRowOut]


__all__ = [
    "FilterOptionsOut",
    "GeneralLedgerOut",
    "GeneralLedgerRowOut",
    "GlAccountOut",
    "GlReportOut",
    "ProfitLossLineOut",
    "ProfitLossOut",
    "StatementPeriodOut",
    "StatementReportOut",
    "StatementRowOut",
    "TransactionRefOut",
    "TrialBalanceOut",
]
