"""Reports domain HTTP endpoints — consolidated GL and P&L."""
from __future__ import annotations

from datetime import date

from flask import request
from flask_login import login_required

from app.reports.presenters import (
    FilterOptionsOut,
    GeneralLedgerOut,
    GeneralLedgerRowOut,
    GlAccountOut,
    GlReportOut,
    ProfitLossLineOut,
    ProfitLossOut,
    StatementPeriodOut,
    StatementReportOut,
    StatementRowOut,
    TransactionRefOut,
    TrialBalanceOut,
)
from app.reports.services import FinancialReportService, GlReportService
from framework.api import BlueprintFactory, ok
from framework.auth import require_role
from framework.base.presenter import money_str
from framework.exceptions import ValidationFailed

bp = BlueprintFactory(
    "gl_reports", __name__, url_prefix="/api/v1/reports"
)


def _parse_date(raw: str | None) -> date | None:
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError:
        raise ValidationFailed("date_invalid_format")


def _bool_arg(name: str) -> bool:
    raw = request.args.get(name)
    if raw is None:
        return False
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _int_arg(name: str) -> int | None:
    raw = request.args.get(name)
    if raw is None or raw.strip() == "":
        return None
    try:
        return int(raw)
    except ValueError as exc:
        raise ValidationFailed("invalid_number") from exc


def _financial_service() -> FinancialReportService:
    return FinancialReportService()


def _statement_response(report: dict) -> dict:
    periods = [
        StatementPeriodOut(
            key=period["key"],
            fromDate=period["from_date"],
            toDate=period["to_date"],
        )
        for period in report["periods"]
    ]
    rows = [
        StatementRowOut.from_row(row)
        for row in report["rows"]
    ]
    return StatementReportOut(
        fromDate=report["from_date"],
        toDate=report["to_date"],
        periods=periods,
        rows=rows,
    ).to_dict()


@bp.get("/gl")
@login_required
def gl_report():
    """Consolidated GL per account: opening, debit, credit, closing."""
    if denied := require_role("admin"):
        return denied
    from_date = _parse_date(request.args.get("from_date"))
    to_date = _parse_date(request.args.get("to_date"))
    report = GlReportService().gl(from_date, to_date)
    items = [
        GlAccountOut(
            accountCode=item["account_code"],
            accountName=item["account_name"],
            accountType=item["account_type"],
            normalBalance=item["normal_balance"],
            isHeader=item["is_header"],
            openingBalance=money_str(item["opening_balance"]),
            debitAmount=money_str(item["debit_amount"]),
            creditAmount=money_str(item["credit_amount"]),
            closingBalance=money_str(item["closing_balance"]),
        )
        for item in report["items"]
    ]
    return ok(
        GlReportOut(
            fromDate=report["from_date"],
            toDate=report["to_date"],
            items=items,
        ).to_dict()
    )


@bp.get("/profit-loss")
@login_required
def profit_loss_report():
    """Basic P&L per period (revenue - expenses)."""
    if denied := require_role("admin"):
        return denied
    from_date = _parse_date(request.args.get("from_date"))
    to_date = _parse_date(request.args.get("to_date"))
    report = GlReportService().profit_loss(from_date, to_date)
    return ok(
        ProfitLossOut(
            fromDate=report["from_date"],
            toDate=report["to_date"],
            revenue=money_str(report["revenue"]),
            expenses=money_str(report["expenses"]),
            netProfit=money_str(report["net_profit"]),
            revenueDetails=[
                ProfitLossLineOut(
                    accountCode=line["account_code"],
                    accountName=line["account_name"],
                    amount=money_str(line["amount"]),
                )
                for line in report["revenue_details"]
            ],
            expenseDetails=[
                ProfitLossLineOut(
                    accountCode=line["account_code"],
                    accountName=line["account_name"],
                    amount=money_str(line["amount"]),
                )
                for line in report["expense_details"]
            ],
        ).to_dict()
    )


@bp.get("/general-ledger")
@login_required
def general_ledger_report():
    if denied := require_role("admin"):
        return denied
    report = _financial_service().general_ledger(
        from_date=_parse_date(request.args.get("from_date")),
        to_date=_parse_date(request.args.get("to_date")),
        account_id=request.args.get("account_id") or None,
        ref_type=request.args.get("ref_type") or None,
        ref_name=request.args.get("ref_name") or None,
        group_by=request.args.get("group_by") or None,
        include_cancelled=_bool_arg("include_cancelled"),
        ascending=_bool_arg("ascending"),
    )
    return ok(
        GeneralLedgerOut(
            fromDate=report["from_date"],
            toDate=report["to_date"],
            groupBy=report["group_by"],
            ascending=report["ascending"],
            entryCount=report["entry_count"],
            rows=[
                GeneralLedgerRowOut.from_row(row)
                for row in report["rows"]
            ],
        ).to_dict()
    )


@bp.get("/general-ledger/options")
@login_required
def general_ledger_options():
    if denied := require_role("admin"):
        return denied
    options = _financial_service().filter_options()
    return ok(
        FilterOptionsOut(
            refTypes=options["ref_types"],
            refNames=[
                TransactionRefOut(
                    value=item["value"],
                    label=item["label"],
                    refType=item["ref_type"],
                )
                for item in options["ref_names"]
            ],
        ).to_dict()
    )


@bp.get("/profit-loss-statement")
@login_required
def profit_loss_statement():
    if denied := require_role("admin"):
        return denied
    report = _financial_service().profit_loss_statement(
        based_on=request.args.get("based_on") or None,
        periodicity=request.args.get("periodicity") or None,
        from_year=_int_arg("from_year"),
        to_year=_int_arg("to_year"),
        count=_int_arg("count"),
        to_date=_parse_date(request.args.get("to_date")),
        consolidate_columns=_bool_arg("consolidate_columns"),
        hide_group_amounts=_bool_arg("hide_group_amounts"),
    )
    return ok(_statement_response(report))


@bp.get("/balance-sheet")
@login_required
def balance_sheet_report():
    if denied := require_role("admin"):
        return denied
    report = _financial_service().balance_sheet(
        based_on=request.args.get("based_on") or None,
        periodicity=request.args.get("periodicity") or None,
        from_year=_int_arg("from_year"),
        to_year=_int_arg("to_year"),
        count=_int_arg("count"),
        to_date=_parse_date(request.args.get("to_date")),
        hide_group_amounts=_bool_arg("hide_group_amounts"),
    )
    return ok(_statement_response(report))


@bp.get("/trial-balance")
@login_required
def trial_balance_report():
    if denied := require_role("admin"):
        return denied
    report = _financial_service().trial_balance(
        from_date=_parse_date(request.args.get("from_date")),
        to_date=_parse_date(request.args.get("to_date")),
        hide_group_amounts=_bool_arg("hide_group_amounts"),
    )
    return ok(
        TrialBalanceOut(
            fromDate=report["from_date"],
            toDate=report["to_date"],
            rows=[
                StatementRowOut.from_row(row)
                for row in report["rows"]
            ],
        ).to_dict()
    )
