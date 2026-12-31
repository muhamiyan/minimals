"""Reports domain service — consolidated GL and basic P&L."""
from __future__ import annotations

import calendar
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from app.company.repositories import FiscalPeriodRepository
from app.reports.repositories import GlReportRepository
from framework.exceptions import ValidationFailed

ZERO = Decimal("0")


class GlReportService:
    """Consolidated GL report (balance per account) and basic P&L."""

    def __init__(self, repo: GlReportRepository | None = None):
        self._repo = repo or GlReportRepository()

    def gl(
        self, from_date: date | None, to_date: date | None
    ) -> dict[str, Any]:
        to_date = to_date or date.today()
        if from_date is not None and from_date > to_date:
            raise ValidationFailed("date_range_invalid")
        opening_map = self._repo.opening_balances(from_date)
        movement_map = self._repo.period_movements(from_date, to_date)
        items = []
        for account in self._repo.list_accounts():
            opening_net = opening_map.get(account.id, ZERO)
            debit, credit = movement_map.get(account.id, (ZERO, ZERO))
            # Balance shown along the normal balance direction
            # (same convention as GET /journals/gl/:id).
            if account.normal_balance == "DEBIT":
                opening = opening_net
                closing = opening + debit - credit
            else:
                opening = -opening_net
                closing = opening + credit - debit
            items.append(
                {
                    "account_code": account.account_code,
                    "account_name": account.name,
                    "account_type": account.account_type,
                    "normal_balance": account.normal_balance,
                    "is_header": account.is_header,
                    "opening_balance": opening,
                    "debit_amount": debit,
                    "credit_amount": credit,
                    "closing_balance": closing,
                }
            )
        return {
            "from_date": from_date.isoformat() if from_date else None,
            "to_date": to_date.isoformat(),
            "items": items,
        }

    def profit_loss(
        self, from_date: date | None, to_date: date | None
    ) -> dict[str, Any]:
        to_date = to_date or date.today()
        if from_date is not None and from_date > to_date:
            raise ValidationFailed("date_range_invalid")
        revenue_lines: list[dict[str, Any]] = []
        expense_lines: list[dict[str, Any]] = []
        revenue_total = ZERO
        expense_total = ZERO
        for account, signed in self._repo.profit_loss_rows(from_date, to_date):
            if signed == 0:
                continue
            amount = signed if account.account_type == "REVENUE" else -signed
            line = {
                "account_code": account.account_code,
                "account_name": account.name,
                "amount": amount,
            }
            if account.account_type == "REVENUE":
                revenue_lines.append(line)
                revenue_total += amount
            else:
                expense_lines.append(line)
                expense_total += amount
        return {
            "from_date": from_date.isoformat() if from_date else None,
            "to_date": to_date.isoformat(),
            "revenue": revenue_total,
            "expenses": expense_total,
            "net_profit": revenue_total - expense_total,
            "revenue_details": revenue_lines,
            "expense_details": expense_lines,
        }


ZERO = Decimal("0")
MONTHS_BY_PERIODICITY = {
    "monthly": 1,
    "quarterly": 3,
    "half_yearly": 6,
    "yearly": 12,
}
STATEMENT_SECTIONS = {
    "profit_loss": ("REVENUE", "EXPENSE"),
    "balance_sheet": ("ASSET", "LIABILITY", "EQUITY"),
    "trial_balance": ("ASSET", "LIABILITY", "REVENUE", "EXPENSE", "EQUITY"),
}


def _add_months(value: date, months: int) -> date:
    index = value.year * 12 + (value.month - 1) + months
    year, month_index = divmod(index, 12)
    month = month_index + 1
    last_day = calendar.monthrange(year, month)[1]
    if value.day == calendar.monthrange(value.year, value.month)[1]:
        day = last_day
    else:
        day = min(value.day, last_day)
    return date(year, month, day)


def _fiscal_year_bounds(value: date, start_month: int) -> tuple[date, date]:
    if value.month >= start_month:
        start = date(value.year, start_month, 1)
    else:
        start = date(value.year - 1, start_month, 1)
    end = _add_months(start, 12) - timedelta(days=1)
    return start, end


def _normalize_periodicity(value: str | None) -> str:
    key = (value or "monthly").strip().lower().replace(" ", "_").replace("-", "_")
    if key not in MONTHS_BY_PERIODICITY:
        raise ValidationFailed("periodicity_invalid")
    return key


def _normalize_based_on(value: str | None) -> str:
    key = (value or "until_date").strip().lower().replace(" ", "_").replace("-", "_")
    if key == "fiscalyear":
        key = "fiscal_year"
    if key not in ("fiscal_year", "until_date"):
        raise ValidationFailed("based_on_invalid")
    return key


def _statement_periods(
    *,
    based_on: str,
    periodicity: str,
    from_year: int | None,
    to_year: int | None,
    count: int | None,
    to_date: date | None,
    start_month: int,
    consolidate_columns: bool,
) -> tuple[date, date, list[dict[str, Any]]]:
    months = MONTHS_BY_PERIODICITY[periodicity]
    today = date.today()
    if based_on == "fiscal_year":
        current_start, current_end = _fiscal_year_bounds(today, start_month)
        from_year = from_year if from_year is not None else current_start.year
        to_year = to_year if to_year is not None else current_end.year
        if (
            min(from_year, to_year) < 2000
            or max(from_year, to_year) > 9999
        ):
            raise ValidationFailed("year_invalid")
        start_day = min(current_start.day, calendar.monthrange(from_year, current_start.month)[1])
        end_day = min(current_end.day, calendar.monthrange(to_year, current_end.month)[1])
        from_date = date(from_year, current_start.month, start_day)
        to_date = date(to_year, current_end.month, end_day)
        if from_date > to_date:
            raise ValidationFailed("year_range_invalid")
        total_months = (
            (to_date.year - from_date.year) * 12
            + (to_date.month - from_date.month)
            + 1
        )
        if total_months > 400:
            raise ValidationFailed("too_many_periods")
        period_count = max(1, (total_months + months - 1) // months)
    else:
        to_date = to_date or today
        count = 3 if count is None else count
        if count < 1:
            raise ValidationFailed("count_must_be_positive")
        if count * months > 400:
            raise ValidationFailed("too_many_periods")
        from_date = _add_months(to_date, -(count * months)) + timedelta(days=1)
        period_count = count
    if from_date > to_date:
        raise ValidationFailed("date_range_invalid")

    if consolidate_columns:
        return (
            from_date,
            to_date,
            [
                {
                    "key": "period",
                    "from_date": from_date,
                    "to_date": to_date,
                }
            ],
        )

    ends = [
        _add_months(to_date, -index * months)
        for index in range(period_count + 1)
    ]
    periods = []
    for index in range(period_count):
        period_end = ends[index]
        period_start = max(ends[index + 1] + timedelta(days=1), from_date)
        periods.append(
            {
                "key": period_end.strftime("period_%Y_%m_%d"),
                "from_date": period_start,
                "to_date": period_end,
            }
        )
    return from_date, to_date, periods


def _account_lookup(accounts):
    by_id = {account.id: account for account in accounts}
    children: dict[str, list] = defaultdict(list)
    for account in accounts:
        if account.parent_id and account.parent_id in by_id:
            children[account.parent_id].append(account)
    for items in children.values():
        items.sort(key=lambda item: item.account_code)
    roots = [
        account
        for account in accounts
        if not account.parent_id or account.parent_id not in by_id
    ]
    roots.sort(key=lambda item: item.account_code)
    ordered = []

    def walk(account):
        ordered.append(account)
        for child in children.get(account.id, []):
            walk(child)

    for root in roots:
        walk(root)
    return by_id, children, ordered


def _account_depth(account, by_id) -> int:
    depth = 0
    seen: set[str] = set()
    parent_id = account.parent_id
    while parent_id and parent_id in by_id and parent_id not in seen:
        seen.add(parent_id)
        depth += 1
        parent_id = by_id[parent_id].parent_id
    return depth


def _is_group_account(account, children) -> bool:
    return bool(account.is_header or children.get(account.id))


def _roll_up(
    values: dict[str, list[Decimal]],
    by_id,
    width: int,
) -> dict[str, list[Decimal]]:
    rolled: dict[str, list[Decimal]] = defaultdict(lambda: [ZERO] * width)
    for account_id, account_values in values.items():
        current = by_id.get(account_id)
        if current is None:
            target = rolled[account_id]
            rolled[account_id] = [
                target[index] + account_values[index]
                for index in range(width)
            ]
            continue
        seen: set[str] = set()
        while current is not None and current.id not in seen:
            seen.add(current.id)
            target = rolled[current.id]
            rolled[current.id] = [
                target[index] + account_values[index]
                for index in range(width)
            ]
            current = by_id.get(current.parent_id) if current.parent_id else None
    return dict(rolled)


def _split_balance(debit: Decimal, credit: Decimal) -> tuple[Decimal, Decimal]:
    balance = debit - credit
    return (max(balance, ZERO), max(-balance, ZERO))


def _sum_lists(lists: list[list[Decimal]], width: int) -> list[Decimal]:
    total = [ZERO] * width
    for values in lists:
        for index in range(width):
            total[index] += values[index]
    return total


class FinancialReportService:
    """Detailed general ledger, financial statements, trial balance."""

    def __init__(
        self,
        repo: GlReportRepository | None = None,
        periods: FiscalPeriodRepository | None = None,
    ):
        self._repo = repo or GlReportRepository()
        self._periods = periods or FiscalPeriodRepository()
        self._account_type_cache: dict[str, str] | None = None

    def _current_fiscal_period(self):
        return self._periods.find_covering(date.today())

    def _fiscal_year_start_month(self) -> int:
        period = self._current_fiscal_period()
        return period.start_date.month if period is not None else 1

    def _fiscal_year_start_for(self, value: date) -> date:
        period = self._periods.find_covering(value)
        if period is not None:
            return period.start_date
        return _fiscal_year_bounds(value, self._fiscal_year_start_month())[0]

    def _accounts(self):
        accounts = self._repo.list_accounts()
        return accounts, *_account_lookup(accounts)

    def _descendant_ids(
        self, account_id: str | None, by_id, children
    ) -> set[str] | None:
        if not account_id:
            return None
        if account_id not in by_id:
            raise ValidationFailed("account_not_found")
        result = {account_id}
        stack = [account_id]
        while stack:
            current = stack.pop()
            for child in children.get(current, []):
                if child.id not in result:
                    result.add(child.id)
                    stack.append(child.id)
        return result

    def _account_type(self, account_id: str) -> str:
        if self._account_type_cache is None:
            self._account_type_cache = {
                account.id: account.account_type
                for account in self._repo.list_accounts()
            }
        return self._account_type_cache.get(account_id, "ASSET")

    @staticmethod
    def _ref_type(
        source_document_type: str | None, journal_template_id: str | None
    ) -> str:
        if source_document_type:
            return source_document_type.upper()
        if journal_template_id:
            return "TRANSACTION"
        return "MANUAL_JOURNAL"

    def general_ledger(
        self,
        *,
        from_date: date | None,
        to_date: date | None,
        account_id: str | None = None,
        ref_type: str | None = None,
        ref_name: str | None = None,
        group_by: str | None = None,
        include_cancelled: bool = False,
        ascending: bool = False,
    ) -> dict[str, Any]:
        accounts, by_id, children, _ordered = self._accounts()
        today = date.today()
        to_date = to_date or today
        from_date = from_date or (to_date - timedelta(days=365))
        if from_date > to_date:
            raise ValidationFailed("date_range_invalid")
        group_mode = (group_by or "none").strip().lower()
        if group_mode not in ("none", "account", "reference"):
            raise ValidationFailed("group_by_invalid")
        ref_type = (ref_type or "").strip().upper() or None
        ref_name = (ref_name or "").strip() or None
        account_ids = self._descendant_ids(account_id, by_id, children)

        entries = self._repo.ledger_entries(
            from_date=from_date,
            to_date=to_date,
            account_ids=account_ids,
            ref_type=ref_type,
            ref_name=ref_name,
            include_cancelled=include_cancelled,
        )
        opening_map: dict[str, Decimal] = {}
        if group_mode != "reference":
            sums = self._repo.account_sums(
                to_date=from_date - timedelta(days=1),
                account_ids=account_ids,
                ref_type=ref_type,
                ref_name=ref_name,
                include_cancelled=include_cancelled,
            )
            opening_map = {
                account_key: debit - credit
                for account_key, (debit, credit) in sums.items()
            }

        groups: dict[str, list[tuple]] = {}
        for entry, transaction, account in entries:
            if group_mode == "account":
                key = account.id
            elif group_mode == "reference":
                key = transaction.id
            else:
                key = ""
            groups.setdefault(key, []).append((entry, transaction, account))
        if group_mode == "account":
            for key in opening_map:
                groups.setdefault(key, [])
            group_keys = sorted(
                groups,
                key=lambda key: by_id[key].account_code if key in by_id else key,
            )
        elif group_mode == "reference":
            group_keys = list(groups)
        else:
            if not groups:
                groups = {"": []}
            group_keys = [""]

        rows: list[dict[str, Any]] = []
        index_counter = 0
        total_debit = ZERO
        total_credit = ZERO
        total_opening = ZERO
        global_opening = sum(opening_map.values(), ZERO)

        for key in group_keys:
            group_entries = groups.get(key, [])
            if group_mode == "account":
                group_account = by_id.get(key)
                group_label = (
                    f"{group_account.account_code} — {group_account.name}"
                    if group_account
                    else key
                )
                opening = opening_map.get(key, ZERO)
            elif group_mode == "reference":
                group_label = ""
                opening = ZERO
            else:
                group_label = ""
                opening = global_opening

            running = opening
            entry_rows = []
            for entry, transaction, account in group_entries:
                running += entry.debit_amount - entry.credit_amount
                ref = self._ref_type(
                    transaction.source_document_type,
                    transaction.journal_template_id,
                )
                entry_rows.append(
                    {
                        "type": "entry",
                        "index": None,
                        "account_id": account.id,
                        "account_code": account.account_code,
                        "account_name": account.name,
                        "group_label": None,
                        "date": transaction.transaction_date.isoformat(),
                        "debit": entry.debit_amount,
                        "credit": entry.credit_amount,
                        "balance": running,
                        "ref_name": transaction.transaction_number
                        or transaction.reference_number,
                        "ref_type": ref,
                        "transaction_id": transaction.id,
                        "description": transaction.description,
                        "is_cancelled": transaction.status == "VOID",
                    }
                )
            if not ascending:
                entry_rows.reverse()
            for row in entry_rows:
                index_counter += 1
                row["index"] = index_counter
            group_rows: list[dict[str, Any]] = []
            if group_mode != "reference":
                group_rows.append(
                    {
                        "type": "opening",
                        "index": None,
                        "account_id": key if group_mode == "account" else None,
                        "account_code": None,
                        "account_name": None,
                        "group_label": group_label or None,
                        "date": None,
                        "debit": ZERO,
                        "credit": ZERO,
                        "balance": opening,
                        "ref_name": None,
                        "ref_type": None,
                        "transaction_id": None,
                        "description": None,
                        "is_cancelled": False,
                    }
                )
            group_rows.extend(entry_rows)
            group_debit = sum((row["debit"] for row in entry_rows), ZERO)
            group_credit = sum((row["credit"] for row in entry_rows), ZERO)
            total_debit += group_debit
            total_credit += group_credit
            total_opening += opening
            rows.extend(group_rows)
            if group_mode in ("account", "reference"):
                end_balance = opening + group_debit - group_credit
                rows.append(
                    {
                        "type": "total",
                        "index": None,
                        "account_id": key if group_mode == "account" else None,
                        "account_code": None,
                        "account_name": None,
                        "group_label": group_label or None,
                        "date": None,
                        "debit": group_debit,
                        "credit": group_credit,
                        "balance": end_balance,
                        "ref_name": None,
                        "ref_type": None,
                        "transaction_id": None,
                        "description": None,
                        "is_cancelled": False,
                    }
                )
                rows.append({"type": "empty", "index": None})

        if not rows or rows[-1].get("type") != "empty":
            rows.append({"type": "empty", "index": None})
        rows.append(
            {
                "type": "closing",
                "index": None,
                "account_id": None,
                "account_code": None,
                "account_name": None,
                "group_label": None,
                "date": None,
                "debit": total_debit,
                "credit": total_credit,
                "balance": total_opening + total_debit - total_credit,
                "ref_name": None,
                "ref_type": None,
                "transaction_id": None,
                "description": None,
                "is_cancelled": False,
            }
        )
        return {
            "from_date": from_date.isoformat(),
            "to_date": to_date.isoformat(),
            "group_by": group_mode,
            "ascending": ascending,
            "entry_count": index_counter,
            "rows": rows,
        }

    def filter_options(self) -> dict[str, Any]:
        ref_types = {"TRANSACTION", "MANUAL_JOURNAL"}
        ref_names = []
        seen = set()
        for (
            number,
            reference,
            source_type,
            template_id,
        ) in self._repo.transaction_references():
            kind = self._ref_type(source_type, template_id)
            ref_types.add(kind)
            if number in seen:
                continue
            seen.add(number)
            label = number
            if reference and reference != number:
                label = f"{number} — {reference}"
            ref_names.append({"value": number, "label": label, "ref_type": kind})
        ordered_types = [
            "TRANSACTION",
            "MANUAL_JOURNAL",
            *sorted(
                kind
                for kind in ref_types
                if kind not in ("TRANSACTION", "MANUAL_JOURNAL")
            ),
        ]
        return {"ref_types": ordered_types, "ref_names": ref_names}

    def _statement_filters(
        self,
        *,
        based_on: str | None,
        periodicity: str | None,
        from_year: int | None,
        to_year: int | None,
        count: int | None,
        to_date: date | None,
        consolidate_columns: bool,
    ):
        start_month = self._fiscal_year_start_month()
        normalized_based_on = _normalize_based_on(based_on)
        normalized_periodicity = _normalize_periodicity(periodicity)
        from_date, to_date, periods = _statement_periods(
            based_on=normalized_based_on,
            periodicity=normalized_periodicity,
            from_year=from_year,
            to_year=to_year,
            count=count,
            to_date=to_date,
            start_month=start_month,
            consolidate_columns=consolidate_columns,
        )
        return from_date, to_date, periods

    def _statement_rows(
        self,
        *,
        values_by_period: list[dict[str, list[Decimal]]],
        section_types: tuple[str, ...],
        hide_group_amounts: bool,
        width: int,
    ) -> tuple[list[dict[str, Any]], dict[str, list[Decimal]]]:
        _accounts, by_id, children, ordered = self._accounts()
        merged: dict[str, list[Decimal]] = {}
        for period_index, sums in enumerate(values_by_period):
            for account_id, values in sums.items():
                target = merged.setdefault(account_id, [ZERO] * width)
                target[period_index] += values[0]
        rolled = _roll_up(merged, by_id, width)

        rows: list[dict[str, Any]] = []
        section_totals: dict[str, list[Decimal]] = {}
        for section_type in section_types:
            section_accounts = [
                account
                for account in ordered
                if account.account_type == section_type and account.id in rolled
            ]
            if not section_accounts:
                continue
            total_values = [ZERO] * width
            for account in section_accounts:
                if _account_depth(account, by_id) == 0:
                    values = rolled[account.id]
                    for index in range(width):
                        total_values[index] += values[index]
            section_totals[section_type] = total_values
            section_rows: list[dict[str, Any]] = []
            for account in section_accounts:
                is_group = _is_group_account(account, children)
                display_values = (
                    [None] * width
                    if hide_group_amounts and is_group
                    else rolled[account.id]
                )
                section_rows.append(
                    {
                        "type": "account",
                        "account_id": account.id,
                        "account_code": account.account_code,
                        "account_name": account.name,
                        "account_type": account.account_type,
                        "indent": _account_depth(account, by_id),
                        "is_group": is_group,
                        "values": display_values,
                    }
                )
            section_rows.append(
                {
                    "type": "total",
                    "account_id": None,
                    "account_code": None,
                    "account_name": None,
                    "account_type": section_type,
                    "indent": 0,
                    "is_group": False,
                    "values": total_values,
                }
            )
            section_rows.append({"type": "empty", "values": [None] * width})
            rows.extend(section_rows)
        if rows:
            rows.pop()
        return rows, section_totals

    def profit_loss_statement(
        self,
        *,
        based_on: str | None = None,
        periodicity: str | None = None,
        from_year: int | None = None,
        to_year: int | None = None,
        count: int | None = None,
        to_date: date | None = None,
        consolidate_columns: bool = False,
        hide_group_amounts: bool = False,
    ) -> dict[str, Any]:
        from_date, to_date, periods = self._statement_filters(
            based_on=based_on,
            periodicity=periodicity,
            from_year=from_year,
            to_year=to_year,
            count=count,
            to_date=to_date,
            consolidate_columns=consolidate_columns,
        )
        include_total = len(periods) > 1
        width = len(periods) + (1 if include_total else 0)
        sums_by_period = self._repo.account_sums_by_periods(
            [
                (period["from_date"], period["to_date"])
                for period in periods
            ],
            account_types=("REVENUE", "EXPENSE"),
            exclude_closing=True,
            include_cancelled=True,
        )
        values_by_period: list[dict[str, list[Decimal]]] = []
        for sums in sums_by_period:
            period_values: dict[str, list[Decimal]] = {}
            for account_id, (debit, credit) in sums.items():
                account_type = self._account_type(account_id)
                period_values[account_id] = [
                    (credit - debit)
                    if account_type == "REVENUE"
                    else (debit - credit)
                ]
            values_by_period.append(period_values)
        rows, totals = self._statement_rows(
            values_by_period=values_by_period,
            section_types=STATEMENT_SECTIONS["profit_loss"],
            hide_group_amounts=hide_group_amounts,
            width=len(periods),
        )
        if include_total and rows:
            for row in rows:
                if row["type"] == "empty":
                    row["values"] = [None] * width
                    continue
                values = row["values"]
                if values and values[0] is not None:
                    row["values"] = [*values, sum(values, ZERO)]
                else:
                    row["values"] = [*values, None]
            for section_type, values in totals.items():
                totals[section_type] = [*values, sum(values, ZERO)]

        result_periods = [
            {
                "key": period["key"],
                "from_date": period["from_date"].isoformat(),
                "to_date": period["to_date"].isoformat(),
            }
            for period in periods
        ]
        if not rows:
            return {
                "from_date": from_date.isoformat(),
                "to_date": to_date.isoformat(),
                "periods": result_periods,
                "rows": [],
            }

        revenue_total = totals.get("REVENUE", [ZERO] * width)
        expense_total = totals.get("EXPENSE", [ZERO] * width)
        profit_values = [
            revenue_total[index] - expense_total[index]
            for index in range(width)
        ]
        rows.append({"type": "empty", "values": [None] * width})
        rows.append(
            {
                "type": "profit",
                "account_id": None,
                "account_code": None,
                "account_name": None,
                "account_type": None,
                "indent": 0,
                "is_group": False,
                "values": profit_values,
            }
        )
        return {
            "from_date": from_date.isoformat(),
            "to_date": to_date.isoformat(),
            "periods": result_periods,
            "rows": rows,
        }

    def balance_sheet(
        self,
        *,
        based_on: str | None = None,
        periodicity: str | None = None,
        from_year: int | None = None,
        to_year: int | None = None,
        count: int | None = None,
        to_date: date | None = None,
        hide_group_amounts: bool = False,
    ) -> dict[str, Any]:
        from_date, to_date, periods = self._statement_filters(
            based_on=based_on,
            periodicity=periodicity,
            from_year=from_year,
            to_year=to_year,
            count=count,
            to_date=to_date,
            consolidate_columns=False,
        )
        width = len(periods)
        sums_by_period = self._repo.account_sums_by_periods(
            [(None, period["to_date"]) for period in periods],
            account_types=(
                "ASSET",
                "LIABILITY",
                "EQUITY",
                "REVENUE",
                "EXPENSE",
            ),
            include_cancelled=True,
        )
        values_by_period: list[dict[str, list[Decimal]]] = []
        profit_by_period: list[Decimal] = []
        for sums in sums_by_period:
            period_values: dict[str, list[Decimal]] = {}
            revenue = ZERO
            expense = ZERO
            for account_id, (debit, credit) in sums.items():
                account_type = self._account_type(account_id)
                if account_type in ("ASSET", "EXPENSE"):
                    value = debit - credit
                else:
                    value = credit - debit
                period_values[account_id] = [value]
                if account_type == "REVENUE":
                    revenue += value
                elif account_type == "EXPENSE":
                    expense += value
            values_by_period.append(period_values)
            profit_by_period.append(revenue - expense)

        rows, totals = self._statement_rows(
            values_by_period=values_by_period,
            section_types=STATEMENT_SECTIONS["balance_sheet"],
            hide_group_amounts=hide_group_amounts,
            width=width,
        )
        if any(value != ZERO for value in profit_by_period):
            liability = totals.get("LIABILITY", [ZERO] * width)
            equity = totals.get("EQUITY", [ZERO] * width)
            credit_total = [
                liability[index] + equity[index] + profit_by_period[index]
                for index in range(width)
            ]
            if rows:
                rows.append({"type": "empty", "values": [None] * width})
            rows.append(
                {
                    "type": "provisional_profit",
                    "account_id": None,
                    "account_code": None,
                    "account_name": None,
                    "account_type": None,
                    "indent": 0,
                    "is_group": False,
                    "values": profit_by_period,
                }
            )
            rows.append(
                {
                    "type": "credit_total",
                    "account_id": None,
                    "account_code": None,
                    "account_name": None,
                    "account_type": None,
                    "indent": 0,
                    "is_group": False,
                    "values": credit_total,
                }
            )
        return {
            "from_date": from_date.isoformat(),
            "to_date": to_date.isoformat(),
            "periods": [
                {
                    "key": period["key"],
                    "from_date": period["from_date"].isoformat(),
                    "to_date": period["to_date"].isoformat(),
                }
                for period in periods
            ],
            "rows": rows,
        }

    def trial_balance(
        self,
        *,
        from_date: date | None = None,
        to_date: date | None = None,
        hide_group_amounts: bool = False,
    ) -> dict[str, Any]:
        current = self._current_fiscal_period()
        if current is not None:
            default_start, default_end = current.start_date, current.end_date
        else:
            default_start, default_end = _fiscal_year_bounds(
                date.today(), self._fiscal_year_start_month()
            )
        from_date = from_date or default_start
        to_date = to_date or default_end
        if from_date > to_date:
            raise ValidationFailed("date_range_invalid")
        fy_start = self._fiscal_year_start_for(from_date)
        _accounts, by_id, children, ordered = self._accounts()

        pre_sums = self._repo.account_sums(
            to_date=fy_start - timedelta(days=1),
            include_cancelled=True,
        )
        opening_raw: dict[str, list[Decimal]] = {}
        earlier_debit = ZERO
        earlier_credit = ZERO
        for account_id, (debit, credit) in pre_sums.items():
            account = by_id.get(account_id)
            if account is None:
                continue
            if account.account_type in ("REVENUE", "EXPENSE"):
                earlier_debit += debit
                earlier_credit += credit
            else:
                opening_raw[account_id] = [debit, credit, ZERO, ZERO]
        if from_date > fy_start:
            current_open = self._repo.account_sums(
                from_date=fy_start,
                to_date=from_date - timedelta(days=1),
                include_cancelled=True,
            )
            for account_id, (debit, credit) in current_open.items():
                target = opening_raw.setdefault(
                    account_id, [ZERO, ZERO, ZERO, ZERO]
                )
                target[0] += debit
                target[1] += credit
        period_sums = self._repo.account_sums(
            from_date=from_date,
            to_date=to_date,
            include_cancelled=True,
        )
        raw_values: dict[str, list[Decimal]] = {}
        for account_id in set(opening_raw) | set(period_sums):
            opening = opening_raw.get(account_id, [ZERO, ZERO, ZERO, ZERO])
            period_debit, period_credit = period_sums.get(
                account_id, (ZERO, ZERO)
            )
            open_debit, open_credit = opening[0], opening[1]
            raw_values[account_id] = [
                open_debit,
                open_credit,
                period_debit,
                period_credit,
                open_debit + period_debit,
                open_credit + period_credit,
            ]
        rolled = _roll_up(raw_values, by_id, 6)

        rows: list[dict[str, Any]] = []
        section_totals: dict[str, list[Decimal]] = {}
        for section_type in STATEMENT_SECTIONS["trial_balance"]:
            section_accounts = [
                account
                for account in ordered
                if account.account_type == section_type and account.id in rolled
            ]
            if not section_accounts:
                continue
            full_values: dict[str, list[Decimal]] = {}
            for account in section_accounts:
                raw = rolled[account.id]
                open_debit, open_credit = _split_balance(raw[0], raw[1])
                close_debit, close_credit = _split_balance(raw[4], raw[5])
                full_values[account.id] = [
                    open_debit,
                    open_credit,
                    raw[2],
                    raw[3],
                    close_debit,
                    close_credit,
                ]
            if hide_group_amounts:
                bases = [
                    full_values[account.id]
                    for account in section_accounts
                    if not _is_group_account(account, children)
                ]
            else:
                bases = [
                    full_values[account.id]
                    for account in section_accounts
                    if _account_depth(account, by_id) == 0
                ]
            total_values = _sum_lists(bases, 6)
            section_totals[section_type] = total_values
            section_rows: list[dict[str, Any]] = []
            for account in section_accounts:
                is_group = _is_group_account(account, children)
                section_rows.append(
                    {
                        "type": "account",
                        "account_id": account.id,
                        "account_code": account.account_code,
                        "account_name": account.name,
                        "account_type": account.account_type,
                        "indent": _account_depth(account, by_id),
                        "is_group": is_group,
                        "values": [None] * 6
                        if hide_group_amounts and is_group
                        else full_values[account.id],
                    }
                )
            section_rows.append(
                {
                    "type": "total",
                    "account_id": None,
                    "account_code": None,
                    "account_name": None,
                    "account_type": section_type,
                    "indent": 0,
                    "is_group": False,
                    "values": total_values,
                }
            )
            section_rows.append({"type": "empty", "values": [None] * 6})
            rows.extend(section_rows)
        if rows:
            rows.pop()

        earlier_total_values = None
        if earlier_debit or earlier_credit:
            earlier_open_debit, earlier_open_credit = _split_balance(
                earlier_debit, earlier_credit
            )
            earlier_total_values = [
                earlier_open_debit,
                earlier_open_credit,
                ZERO,
                ZERO,
                earlier_open_debit,
                earlier_open_credit,
            ]
            if rows:
                rows.append({"type": "empty", "values": [None] * 6})
            rows.append(
                {
                    "type": "earlier_profit",
                    "account_id": None,
                    "account_code": None,
                    "account_name": None,
                    "account_type": None,
                    "indent": 0,
                    "is_group": False,
                    "values": earlier_total_values,
                }
            )
        all_totals = [*section_totals.values()]
        if earlier_total_values is not None:
            all_totals.append(earlier_total_values)
        if all_totals:
            grand_total = _sum_lists(all_totals, 6)
            if rows:
                rows.append({"type": "empty", "values": [None] * 6})
            rows.append(
                {
                    "type": "total_grand",
                    "account_id": None,
                    "account_code": None,
                    "account_name": None,
                    "account_type": None,
                    "indent": 0,
                    "is_group": False,
                    "values": grand_total,
                }
            )
        return {
            "from_date": from_date.isoformat(),
            "to_date": to_date.isoformat(),
            "rows": rows,
        }


__all__ = ["FinancialReportService", "GlReportService"]
