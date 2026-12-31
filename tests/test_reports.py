"""Reports domain tests — consolidated GL and P&L."""
from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal

from app.company.models import FiscalPeriod
from app.transactions.models import JournalEntry, Transaction
from framework.extensions import db


def _account(admin, code, name, type_, normal, **overrides):
    payload = {
        "accountCode": code,
        "name": name,
        "accountType": type_,
        "normalBalance": normal,
    }
    payload.update(overrides)
    response = admin.post("/api/v1/coa/accounts", json=payload)
    assert response.status_code == 201, response.get_json()
    return response.get_json()


def _post(app, number, txn_date, lines, *, status="POSTED", closing=False):
    with app.app_context():
        transaction = Transaction(
            transaction_number=number,
            transaction_date=txn_date,
            amount=sum(
                (debit for _account_id, debit, _credit in lines), Decimal("0")
            ),
            description=f"Jurnal {number}",
            status=status,
            posted_at=datetime.now(UTC) if status == "POSTED" else None,
        )
        db.session.add(transaction)
        db.session.flush()
        if closing:
            db.session.add(
                FiscalPeriod(
                    name=f"FY {number}",
                    start_date=date(2025, 1, 1),
                    end_date=date(2025, 12, 31),
                    status="CLOSED",
                    closing_transaction_id=transaction.id,
                )
            )
        for index, (account_id, debit, credit) in enumerate(lines, start=1):
            db.session.add(
                JournalEntry(
                    journal_number=f"{number}-{index}",
                    transaction_id=transaction.id,
                    account_id=account_id,
                    debit_amount=debit,
                    credit_amount=credit,
                )
            )
        db.session.commit()


def test_gl_report_opening_and_closing(app, admin):
    kas = _account(admin, "1.1.01", "Kas", "ASSET", "DEBIT")
    modal = _account(admin, "3.1.01", "Modal", "EQUITY", "CREDIT")
    _post(
        app,
        "TRX-2025-0001",
        date(2025, 1, 5),
        [(kas["id"], Decimal("1000000"), Decimal("0")),
         (modal["id"], Decimal("0"), Decimal("1000000"))],
    )

    response = admin.get(
        "/api/v1/reports/gl",
        query_string={"from_date": "2025-01-01", "to_date": "2025-01-31"},
    )
    assert response.status_code == 200, response.get_json()
    items = {item["accountCode"]: item for item in response.get_json()["items"]}
    assert items["1.1.01"]["openingBalance"] == "0"
    assert items["1.1.01"]["debitAmount"] == "1000000"
    assert items["1.1.01"]["creditAmount"] == "0"
    assert items["1.1.01"]["closingBalance"] == "1000000"
    assert items["3.1.01"]["creditAmount"] == "1000000"
    assert items["3.1.01"]["closingBalance"] == "1000000"

    response = admin.get(
        "/api/v1/reports/gl",
        query_string={"from_date": "2025-01-06", "to_date": "2025-01-31"},
    )
    items = {item["accountCode"]: item for item in response.get_json()["items"]}
    assert items["1.1.01"]["openingBalance"] == "1000000"
    assert items["1.1.01"]["debitAmount"] == "0"
    assert items["1.1.01"]["closingBalance"] == "1000000"
    assert items["3.1.01"]["openingBalance"] == "1000000"


def test_gl_report_excludes_draft(app, admin):
    kas = _account(admin, "1.1.01", "Kas", "ASSET", "DEBIT")
    modal = _account(admin, "3.1.01", "Modal", "EQUITY", "CREDIT")
    _post(
        app,
        "TRX-2025-0009",
        date(2025, 1, 8),
        [(kas["id"], Decimal("500000"), Decimal("0")),
         (modal["id"], Decimal("0"), Decimal("500000"))],
        status="DRAFT",
    )

    response = admin.get(
        "/api/v1/reports/gl",
        query_string={"from_date": "2025-01-01", "to_date": "2025-01-31"},
    )
    assert response.status_code == 200
    items = {item["accountCode"]: item for item in response.get_json()["items"]}
    assert items["1.1.01"]["debitAmount"] == "0"


def test_profit_loss_report(app, admin):
    kas = _account(admin, "1.1.01", "Kas", "ASSET", "DEBIT")
    revenue = _account(admin, "4.1.01", "Pendapatan", "REVENUE", "CREDIT")
    expense = _account(admin, "6.1.01", "Beban", "EXPENSE", "DEBIT")
    _post(
        app,
        "TRX-2025-0002",
        date(2025, 1, 10),
        [(kas["id"], Decimal("1000000"), Decimal("0")),
         (revenue["id"], Decimal("0"), Decimal("1000000"))],
    )
    _post(
        app,
        "TRX-2025-0003",
        date(2025, 1, 12),
        [(expense["id"], Decimal("400000"), Decimal("0")),
         (kas["id"], Decimal("0"), Decimal("400000"))],
    )
    _post(
        app,
        "TRX-2025-0004",
        date(2025, 1, 12),
        [(revenue["id"], Decimal("50000"), Decimal("0")),
         (kas["id"], Decimal("0"), Decimal("50000"))],
        closing=True,
    )

    response = admin.get(
        "/api/v1/reports/profit-loss",
        query_string={"from_date": "2025-01-01", "to_date": "2025-01-31"},
    )
    assert response.status_code == 200, response.get_json()
    body = response.get_json()
    assert body["revenue"] == "1000000"
    assert body["expenses"] == "400000"
    assert body["netProfit"] == "600000"
    assert [line["accountCode"] for line in body["revenueDetails"]] == ["4.1.01"]
    assert [line["accountCode"] for line in body["expenseDetails"]] == ["6.1.01"]


def test_reports_read_requires_admin(client, member):
    assert client.get("/api/v1/reports/gl").status_code == 401
    assert member.get("/api/v1/reports/profit-loss").status_code == 403


def test_reports_reject_invalid_date(admin):
    response = admin.get(
        "/api/v1/reports/gl", query_string={"from_date": "not-a-date"}
    )
    assert response.status_code == 400
    assert response.get_json()["message"] == "date_invalid_format"


# ----------------------------------------------------------------------
# Detailed reports
# ----------------------------------------------------------------------
def _seed_ledger(app, admin):
    assets = _account(
        admin, "1", "Aset", "ASSET", "DEBIT", isHeader=True
    )
    cash = _account(
        admin, "1.1.01", "Kas", "ASSET", "DEBIT", parentId=assets["id"]
    )
    revenues = _account(
        admin, "4", "Pendapatan", "REVENUE", "CREDIT", isHeader=True
    )
    revenue = _account(
        admin,
        "4.1.01",
        "Penjualan",
        "REVENUE",
        "CREDIT",
        parentId=revenues["id"],
    )
    expenses = _account(
        admin, "6", "Beban", "EXPENSE", "DEBIT", isHeader=True
    )
    expense = _account(
        admin,
        "6.1.01",
        "Operasional",
        "EXPENSE",
        "DEBIT",
        parentId=expenses["id"],
    )
    equity = _account(admin, "3.1.01", "Modal", "EQUITY", "CREDIT")
    _post(
        app,
        "TRX-2025-0100",
        date(2025, 12, 15),
        [
            (cash["id"], Decimal("1000000"), Decimal("0")),
            (revenue["id"], Decimal("0"), Decimal("1000000")),
        ],
    )
    _post(
        app,
        "TRX-2026-0001",
        date(2026, 1, 10),
        [
            (cash["id"], Decimal("500000"), Decimal("0")),
            (revenue["id"], Decimal("0"), Decimal("500000")),
        ],
    )
    _post(
        app,
        "TRX-2026-0002",
        date(2026, 1, 20),
        [
            (expense["id"], Decimal("200000"), Decimal("0")),
            (cash["id"], Decimal("0"), Decimal("200000")),
        ],
    )
    return {
        "assets": assets,
        "cash": cash,
        "revenue": revenue,
        "expense": expense,
        "equity": equity,
    }


def test_detailed_general_ledger_groups_filters_and_balances(app, admin):
    accounts = _seed_ledger(app, admin)
    response = admin.get(
        "/api/v1/reports/general-ledger",
        query_string={
            "from_date": "2026-01-01",
            "to_date": "2026-01-31",
            "group_by": "account",
        },
    )
    assert response.status_code == 200, response.get_json()
    body = response.get_json()
    assert body["fromDate"] == "2026-01-01"
    assert body["toDate"] == "2026-01-31"
    assert body["entryCount"] == 4
    rows = body["rows"]
    opening_cash = next(
        row
        for row in rows
        if row["type"] == "opening"
        and row.get("groupLabel") == "1.1.01 — Kas"
    )
    assert opening_cash["balance"] == "1000000"
    totals = [row for row in rows if row["type"] == "total"]
    by_group = {row["groupLabel"]: row for row in totals}
    assert by_group["1.1.01 — Kas"]["debit"] == "500000"
    assert by_group["1.1.01 — Kas"]["credit"] == "200000"
    assert by_group["1.1.01 — Kas"]["balance"] == "1300000"
    assert by_group["6.1.01 — Operasional"]["debit"] == "200000"
    closing = rows[-1]
    assert closing["type"] == "closing"
    assert closing["debit"] == "700000"
    assert closing["credit"] == "700000"
    assert closing["balance"] == "0"

    cash_only = admin.get(
        "/api/v1/reports/general-ledger",
        query_string={
            "from_date": "2026-01-01",
            "to_date": "2026-01-31",
            "account_id": accounts["cash"]["id"],
        },
    )
    assert cash_only.status_code == 200, cash_only.get_json()
    entries = [
        row for row in cash_only.get_json()["rows"] if row["type"] == "entry"
    ]
    # Newest first by default, balances follow chronological order.
    assert [row["refName"] for row in entries] == [
        "TRX-2026-0002",
        "TRX-2026-0001",
    ]
    assert [row["balance"] for row in entries] == ["1300000", "1500000"]
    assert all(row["accountCode"] == "1.1.01" for row in entries)

    ascending = admin.get(
        "/api/v1/reports/general-ledger",
        query_string={
            "from_date": "2026-01-01",
            "to_date": "2026-01-31",
            "account_id": accounts["cash"]["id"],
            "ascending": "true",
            "ref_type": "MANUAL_JOURNAL",
            "ref_name": "TRX-2026-0001",
        },
    )
    assert ascending.status_code == 200, ascending.get_json()
    entry_rows = [
        row for row in ascending.get_json()["rows"] if row["type"] == "entry"
    ]
    assert len(entry_rows) == 1
    assert entry_rows[0]["refName"] == "TRX-2026-0001"
    assert entry_rows[0]["refType"] == "MANUAL_JOURNAL"
    assert entry_rows[0]["transactionId"]


def test_general_ledger_options_and_admin_guard(app, admin, member):
    _seed_ledger(app, admin)
    response = admin.get("/api/v1/reports/general-ledger/options")
    assert response.status_code == 200, response.get_json()
    body = response.get_json()
    assert "MANUAL_JOURNAL" in body["refTypes"]
    assert any(
        item["value"] == "TRX-2026-0001"
        and item["refType"] == "MANUAL_JOURNAL"
        for item in body["refNames"]
    )
    assert member.get("/api/v1/reports/general-ledger").status_code == 403
    assert member.get("/api/v1/reports/general-ledger/options").status_code == 403
    assert member.get("/api/v1/reports/profit-loss-statement").status_code == 403
    assert member.get("/api/v1/reports/balance-sheet").status_code == 403
    assert member.get("/api/v1/reports/trial-balance").status_code == 403


def test_profit_loss_statement_multi_period_and_consolidation(app, admin):
    _seed_ledger(app, admin)
    response = admin.get(
        "/api/v1/reports/profit-loss-statement",
        query_string={
            "based_on": "until_date",
            "periodicity": "monthly",
            "count": 2,
            "to_date": "2026-01-31",
        },
    )
    assert response.status_code == 200, response.get_json()
    body = response.get_json()
    assert [period["key"] for period in body["periods"]] == [
        "period_2026_01_31",
        "period_2025_12_31",
    ]
    rows = body["rows"]
    revenue_header = next(
        row for row in rows if row.get("accountCode") == "4"
    )
    assert revenue_header["isGroup"] is True
    revenue = next(row for row in rows if row.get("accountCode") == "4.1.01")
    expense = next(row for row in rows if row.get("accountCode") == "6.1.01")
    profit = next(row for row in rows if row["type"] == "profit")
    assert revenue["values"] == ["500000", "1000000", "1500000"]
    assert expense["values"] == ["200000", "0", "200000"]
    assert profit["values"] == ["300000", "1000000", "1300000"]

    consolidated = admin.get(
        "/api/v1/reports/profit-loss-statement",
        query_string={
            "based_on": "until_date",
            "periodicity": "monthly",
            "count": 2,
            "to_date": "2026-01-31",
            "consolidate_columns": "true",
        },
    )
    assert consolidated.status_code == 200, consolidated.get_json()
    cbody = consolidated.get_json()
    assert len(cbody["periods"]) == 1
    con_revenue = next(
        row for row in cbody["rows"] if row.get("accountCode") == "4.1.01"
    )
    con_profit = next(
        row for row in cbody["rows"] if row["type"] == "profit"
    )
    assert con_revenue["values"] == ["1500000"]
    assert con_profit["values"] == ["1300000"]

    hidden = admin.get(
        "/api/v1/reports/profit-loss-statement",
        query_string={
            "based_on": "until_date",
            "periodicity": "monthly",
            "count": 2,
            "to_date": "2026-01-31",
            "hide_group_amounts": "true",
        },
    )
    hidden_header = next(
        row
        for row in hidden.get_json()["rows"]
        if row.get("accountCode") == "4"
    )
    assert hidden_header["values"] == [None, None, None]

    fiscal = admin.get(
        "/api/v1/reports/profit-loss-statement",
        query_string={
            "based_on": "fiscal_year",
            "periodicity": "quarterly",
            "from_year": 2026,
            "to_year": 2026,
        },
    )
    assert fiscal.status_code == 200, fiscal.get_json()
    assert len(fiscal.get_json()["periods"]) == 4


def test_balance_sheet_and_trial_balance(app, admin):
    _seed_ledger(app, admin)
    balance = admin.get(
        "/api/v1/reports/balance-sheet",
        query_string={
            "based_on": "until_date",
            "periodicity": "monthly",
            "count": 1,
            "to_date": "2026-01-31",
        },
    )
    assert balance.status_code == 200, balance.get_json()
    body = balance.get_json()
    assert len(body["periods"]) == 1
    cash = next(row for row in body["rows"] if row.get("accountCode") == "1.1.01")
    assert cash["values"] == ["1300000"]
    profit = next(
        row for row in body["rows"] if row["type"] == "provisional_profit"
    )
    assert profit["values"] == ["1300000"]
    credit_total = next(
        row for row in body["rows"] if row["type"] == "credit_total"
    )
    assert credit_total["values"] == ["1300000"]

    trial = admin.get(
        "/api/v1/reports/trial-balance",
        query_string={
            "from_date": "2026-01-01",
            "to_date": "2026-01-31",
        },
    )
    assert trial.status_code == 200, trial.get_json()
    tbody = trial.get_json()
    trows = tbody["rows"]
    cash_row = next(row for row in trows if row.get("accountCode") == "1.1.01")
    assert cash_row["values"] == [
        "1000000",
        "0",
        "500000",
        "200000",
        "1300000",
        "0",
    ]
    earlier = next(row for row in trows if row["type"] == "earlier_profit")
    assert earlier["values"] == ["0", "1000000", "0", "0", "0", "1000000"]
    grand = next(row for row in trows if row["type"] == "total_grand")
    assert grand["values"] == [
        "1000000",
        "1000000",
        "700000",
        "700000",
        "1500000",
        "1500000",
    ]

    hidden = admin.get(
        "/api/v1/reports/trial-balance",
        query_string={
            "from_date": "2026-01-01",
            "to_date": "2026-01-31",
            "hide_group_amounts": "true",
        },
    )
    hidden_asset = next(
        row for row in hidden.get_json()["rows"] if row.get("accountCode") == "1"
    )
    assert hidden_asset["values"] == [None] * 6


def test_detailed_report_validation(admin):
    invalid = [
        ("/api/v1/reports/general-ledger", {"from_date": "bad"}),
        (
            "/api/v1/reports/general-ledger",
            {"from_date": "2026-02-01", "to_date": "2026-01-01"},
        ),
        (
            "/api/v1/reports/profit-loss-statement",
            {"based_on": "invalid"},
        ),
        (
            "/api/v1/reports/profit-loss-statement",
            {"periodicity": "invalid"},
        ),
        (
            "/api/v1/reports/trial-balance",
            {"from_date": "2026-02-01", "to_date": "2026-01-01"},
        ),
    ]
    for url, query in invalid:
        response = admin.get(url, query_string=query)
        assert response.status_code == 400, (url, query, response.get_json())


def test_basic_reports_reject_reversed_date_range(admin):
    for url in (
        "/api/v1/reports/gl",
        "/api/v1/reports/profit-loss",
    ):
        response = admin.get(
            url,
            query_string={
                "from_date": "2026-02-01",
                "to_date": "2026-01-01",
            },
        )
        assert response.status_code == 400, (url, response.get_json())
        assert response.get_json()["message"] == "date_range_invalid"


def test_statement_rejects_too_many_periods_and_out_of_range_year(
    admin,
):
    too_many = admin.get(
        "/api/v1/reports/profit-loss-statement",
        query_string={
            "based_on": "fiscal_year",
            "periodicity": "monthly",
            "from_year": 2000,
            "to_year": 2100,
        },
    )
    assert too_many.status_code == 400
    assert too_many.get_json()["message"] == "too_many_periods"

    bad_year = admin.get(
        "/api/v1/reports/balance-sheet",
        query_string={
            "based_on": "fiscal_year",
            "periodicity": "yearly",
            "from_year": 2026,
            "to_year": 10000,
        },
    )
    assert bad_year.status_code == 400
    assert bad_year.get_json()["message"] == "year_invalid"
