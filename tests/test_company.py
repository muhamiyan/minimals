"""Company domain tests — single-row config + bridge account validation."""
from __future__ import annotations

from decimal import Decimal

from app.company.money import (
    MoneyConfig,
    get_money_config,
    quantize_journal,
    quantize_money,
    quantize_unit_cost,
)


def _config_payload(**overrides):
    payload = {
        "companyName": "UD Makmur Sejahtera",
        "address": "Jl. Contoh No. 1",
        "phone": "081234567890",
        "email": "info@makmur.example",
        "nitku": "001234567",
        "fiscalYearStartMonth": 1,
        "currencyCode": "IDR",
        "industry": "trading",
    }
    payload.update(overrides)
    return payload


def _create_account(admin, code="1.1.90", **overrides) -> dict:
    payload = {
        "accountCode": code,
        "name": "Akun Uji",
        "accountType": "ASSET",
        "normalBalance": "DEBIT",
    }
    payload.update(overrides)
    response = admin.post("/api/v1/coa/accounts", json=payload)
    assert response.status_code == 201, response.get_json()
    return response.get_json()


def test_patch_bridge_account_rejects_wrong_type(admin):
    """Piutang usaha harus ASSET — EXPENSE ditolak."""
    expense = _create_account(
        admin, code="5.1.90",
        name="Beban", accountType="EXPENSE",
    )
    response = admin.patch(
        "/api/v1/company",
        json={"receivableAccountId": expense["id"]},
    )
    assert response.status_code == 422
    assert response.get_json()["message"] == "account_type_mismatch"


def test_patch_bridge_account_rejects_header(admin):
    """Akun header (grup) tidak bisa jadi link bridge."""
    header = _create_account(
        admin, code="1.1", name="Harta Lancar", isHeader=True,
    )
    response = admin.patch(
        "/api/v1/company",
        json={"payableAccountId": header["id"]},
    )
    assert response.status_code == 422
    assert response.get_json()["message"] == "account_not_postable"


def test_patch_invalid_currency(admin):
    response = admin.patch(
        "/api/v1/company", json=_config_payload(currencyCode="XYZ")
    )
    assert response.status_code == 400
    assert response.get_json()["message"] == "currency_code_invalid_currency_code"


def test_patch_invalid_fiscal_month(admin):
    response = admin.patch(
        "/api/v1/company", json=_config_payload(fiscalYearStartMonth=13)
    )
    assert response.status_code == 400
    assert response.get_json()["message"] == "fiscal_year_start_month_must_be_at_most_12"


def test_patch_bridge_account_not_found(admin):
    response = admin.patch(
        "/api/v1/company",
        json={
            "receivableAccountId": "00000000-0000-0000-0000-000000000000"
        },
    )
    assert response.status_code == 404
    assert response.get_json()["message"] == "account_not_found"


def test_company_endpoints_require_admin(member):
    assert member.get("/api/v1/company").status_code == 403
    assert member.patch(
        "/api/v1/company", json=_config_payload()
    ).status_code == 403


def test_patch_money_config_roundtrip(admin):
    response = admin.patch(
        "/api/v1/company",
        json=_config_payload(
            currencyCode="JPY",
            moneyFractionDigits=0,
            roundingMode="HALF_EVEN",
        ),
    )
    assert response.status_code == 200, response.get_json()
    body = response.get_json()
    assert body["currencyCode"] == "JPY"
    assert body["moneyFractionDigits"] == 0
    assert body["roundingMode"] == "HALF_EVEN"


def test_patch_date_format_roundtrip(admin):
    response = admin.patch(
        "/api/v1/company",
        json={"dateFormat": "dd/mm/yyyy"},
    )
    assert response.status_code == 200, response.get_json()
    assert response.get_json()["dateFormat"] == "dd/mm/yyyy"

    reloaded = admin.get("/api/v1/company")
    assert reloaded.get_json()["dateFormat"] == "dd/mm/yyyy"


def test_patch_invalid_date_format(admin):
    response = admin.patch(
        "/api/v1/company",
        json={"dateFormat": "yyyy/MM/dd"},
    )
    assert response.status_code == 400
    assert (
        response.get_json()["message"]
        == "date_format_invalid_date_format"
    )


def test_patch_invalid_rounding_mode(admin):
    response = admin.patch(
        "/api/v1/company",
        json=_config_payload(roundingMode="SIDeways"),
    )
    assert response.status_code == 400
    assert (
        response.get_json()["message"]
        == "rounding_mode_invalid_rounding_mode"
    )


def test_patch_fraction_digits_out_of_range(admin):
    response = admin.patch(
        "/api/v1/company",
        json=_config_payload(moneyFractionDigits=3),
    )
    assert response.status_code == 400


def test_money_resolver_defaults_and_modes():
    half_up = MoneyConfig()
    assert quantize_money(Decimal("1.005"), half_up) == Decimal("1.01")
    assert quantize_money(Decimal("-1.005"), half_up) == Decimal("-1.01")

    half_even = MoneyConfig(rounding_mode="HALF_EVEN")
    assert quantize_money(Decimal("1.005"), half_even) == Decimal("1.00")
    assert quantize_money(Decimal("1.015"), half_even) == Decimal("1.02")
    assert quantize_journal(Decimal("2.5"), half_even) == Decimal("2")
    assert quantize_journal(Decimal("3.5"), half_even) == Decimal("4")

    whole = MoneyConfig(fraction_digits=0)
    assert whole.quantum == Decimal("1")
    assert quantize_money(Decimal("123.6"), whole) == Decimal("124")

    floor_cfg = MoneyConfig(rounding_mode="FLOOR")
    assert quantize_money(Decimal("-1.001"), floor_cfg) == Decimal("-1.01")

    assert quantize_unit_cost(Decimal("1.23456")) == Decimal("1.2346")

    from framework.base.presenter import money_str

    assert money_str(quantize_money(Decimal("-0.001"), half_up)) == "0"


def test_get_money_config_reads_patched_company(admin, app):
    response = admin.patch(
        "/api/v1/company",
        json=_config_payload(
            currencyCode="USD",
            moneyFractionDigits=2,
            roundingMode="DOWN",
        ),
    )
    assert response.status_code == 200, response.get_json()
    with app.app_context():
        config = get_money_config()
    assert config.currency_code == "USD"
    assert config.fraction_digits == 2
    assert config.rounding_mode == "DOWN"


def test_money_config_cache_invalidated_by_company_update(app):
    from app.company.dto import CompanyUpdateIn
    from app.company.services import CompanyService

    with app.app_context():
        assert get_money_config().rounding_mode == "HALF_UP"
        dto = CompanyUpdateIn.validate(
            {
                "companyName": "UD Cache",
                "currencyCode": "USD",
                "moneyFractionDigits": 2,
                "roundingMode": "DOWN",
            }
        )
        CompanyService().update(dto, actor_id="test-actor")
        refreshed = get_money_config()
    assert refreshed.currency_code == "USD"
    assert refreshed.rounding_mode == "DOWN"


def test_print_profile_readable_by_member_and_requires_login(
    admin, member, client
):
    patched = admin.patch(
        "/api/v1/company",
        json=_config_payload(companyName="PT Print Profil"),
    )
    assert patched.status_code == 200, patched.get_json()

    response = member.get("/api/v1/company/print-profile")
    assert response.status_code == 200
    body = response.get_json()
    assert body["companyName"] == "PT Print Profil"
    assert body["address"] == "Jl. Contoh No. 1"
    assert "receivableAccountId" not in body
    assert client.get("/api/v1/company/print-profile").status_code == 401


def test_fiscal_period_close_reopen_closing_entry_link(admin):
    cash = _create_account(
        admin, "1.1.01", name="Kas", accountType="ASSET", normalBalance="DEBIT"
    )
    revenue = _create_account(
        admin,
        "4.1.01",
        name="Pendapatan",
        accountType="REVENUE",
        normalBalance="CREDIT",
    )
    equity = _create_account(
        admin,
        "3.1.01",
        name="Laba Ditahan",
        accountType="EQUITY",
        normalBalance="CREDIT",
    )
    patched = admin.patch(
        "/api/v1/company",
        json=_config_payload(retainedEarningsAccountId=equity["id"]),
    )
    assert patched.status_code == 200, patched.get_json()

    journal = admin.post(
        "/api/v1/journals/manual",
        json={
            "transactionDate": "2026-06-01",
            "description": "Pendapatan uji tutup buku",
            "lines": [
                {
                    "accountId": cash["id"],
                    "position": "DEBIT",
                    "amount": "500000",
                },
                {
                    "accountId": revenue["id"],
                    "position": "CREDIT",
                    "amount": "500000",
                },
            ],
        },
    )
    assert journal.status_code == 201, journal.get_json()
    posted = admin.post(f"/api/v1/journals/manual/{journal.get_json()['id']}/post")
    assert posted.status_code == 200, posted.get_json()

    period = admin.post(
        "/api/v1/company/fiscal-periods",
        json={
            "name": "FY 2026",
            "startDate": "2026-01-01",
            "endDate": "2026-12-31",
        },
    )
    assert period.status_code == 201, period.get_json()
    period_id = period.get_json()["id"]

    closed = admin.post(f"/api/v1/company/fiscal-periods/{period_id}/close")
    assert closed.status_code == 200, closed.get_json()
    closed_body = closed.get_json()
    assert closed_body["status"] == "CLOSED"
    closing_id = closed_body["closingTransactionId"]
    assert closing_id is not None

    links = admin.get(f"/api/v1/transactions/{closing_id}/links").get_json()
    assert [item["type"] for item in links["items"]] == ["FISCAL_PERIOD"]
    assert links["items"][0]["id"] == period_id

    closing_detail = admin.get(f"/api/v1/transactions/{closing_id}")
    assert closing_detail.status_code == 200
    assert closing_detail.get_json()["fiscalPeriodId"] == period_id

    void_attempt = admin.post(
        f"/api/v1/transactions/{closing_id}/void",
        json={"reason": "OTHER"},
    )
    assert void_attempt.status_code == 422
    assert (
        void_attempt.get_json()["message"]
        == "closing_entry_cannot_be_voided"
    )

    profit_loss = admin.get(
        "/api/v1/reports/profit-loss",
        query_string={"from_date": "2026-01-01", "to_date": "2026-12-31"},
    )
    assert profit_loss.status_code == 200, profit_loss.get_json()
    assert profit_loss.get_json()["revenue"] == "500000"

    reopened = admin.post(f"/api/v1/company/fiscal-periods/{period_id}/reopen")
    assert reopened.status_code == 200, reopened.get_json()
    assert reopened.get_json()["status"] == "OPEN"
    assert reopened.get_json().get("closingTransactionId") is None

    closing_detail = admin.get(f"/api/v1/transactions/{closing_id}")
    assert closing_detail.status_code == 200
    assert closing_detail.get_json()["status"] == "VOID"
    links_after = admin.get(f"/api/v1/transactions/{closing_id}/links").get_json()
    assert links_after["items"] == []


def test_fiscal_year_required_default_and_roundtrip(admin):
    initial = admin.get("/api/v1/company")
    assert initial.status_code == 200
    assert initial.get_json()["fiscalYearRequired"] is False

    patched = admin.patch(
        "/api/v1/company",
        json=_config_payload(fiscalYearRequired=True),
    )
    assert patched.status_code == 200, patched.get_json()
    assert patched.get_json()["fiscalYearRequired"] is True

    reloaded = admin.get("/api/v1/company")
    assert reloaded.get_json()["fiscalYearRequired"] is True


def test_fiscal_settings_member_session_and_options(admin, member, client):
    created = admin.post(
        "/api/v1/company/fiscal-periods",
        json={
            "name": "FY 2026",
            "startDate": "2026-01-01",
            "endDate": "2026-12-31",
        },
    )
    assert created.status_code == 201, created.get_json()
    period_id = created.get_json()["id"]

    response = member.get("/api/v1/company/fiscal-settings")
    assert response.status_code == 200, response.get_json()
    body = response.get_json()
    assert body["fiscalYearRequired"] is False
    assert [item["id"] for item in body["items"]] == [period_id]
    item = body["items"][0]
    assert item["name"] == "FY 2026"
    assert item["status"] == "OPEN"
    assert item["startDate"] == "2026-01-01"
    assert item["endDate"] == "2026-12-31"
    assert "closedBy" not in item
    assert client.get("/api/v1/company/fiscal-settings").status_code == 401
    assert member.get("/api/v1/company").status_code == 403


def test_fiscal_period_close_in_required_mode_links_closing_entry(admin):
    cash = _create_account(
        admin, "1.1.02", name="Kas Fiskal", accountType="ASSET",
        normalBalance="DEBIT",
    )
    revenue = _create_account(
        admin,
        "4.1.02",
        name="Pendapatan Fiskal",
        accountType="REVENUE",
        normalBalance="CREDIT",
    )
    equity = _create_account(
        admin,
        "3.1.02",
        name="Laba Ditahan Fiskal",
        accountType="EQUITY",
        normalBalance="CREDIT",
    )
    patched = admin.patch(
        "/api/v1/company",
        json=_config_payload(
            retainedEarningsAccountId=equity["id"],
            fiscalYearRequired=True,
        ),
    )
    assert patched.status_code == 200, patched.get_json()

    period = admin.post(
        "/api/v1/company/fiscal-periods",
        json={
            "name": "FY 2026 Wajib",
            "startDate": "2026-01-01",
            "endDate": "2026-12-31",
        },
    )
    assert period.status_code == 201, period.get_json()
    period_id = period.get_json()["id"]

    journal_payload = {
        "transactionDate": "2026-06-01",
        "fiscalPeriodId": period_id,
        "description": "Pendapatan wajib fiskal",
        "lines": [
            {
                "accountId": cash["id"],
                "position": "DEBIT",
                "amount": "250000",
            },
            {
                "accountId": revenue["id"],
                "position": "CREDIT",
                "amount": "250000",
            },
        ],
    }
    journal = admin.post("/api/v1/journals/manual", json=journal_payload)
    assert journal.status_code == 201, journal.get_json()
    posted = admin.post(
        f"/api/v1/journals/manual/{journal.get_json()['id']}/post"
    )
    assert posted.status_code == 200, posted.get_json()

    closed = admin.post(
        f"/api/v1/company/fiscal-periods/{period_id}/close"
    )
    assert closed.status_code == 200, closed.get_json()
    closing_id = closed.get_json()["closingTransactionId"]
    assert closing_id is not None

    closing = admin.get(f"/api/v1/transactions/{closing_id}")
    assert closing.status_code == 200, closing.get_json()
    assert closing.get_json()["status"] == "POSTED"
    assert closing.get_json()["fiscalPeriodId"] == period_id
    assert closing.get_json()["closingEntry"] is True

    rejected = admin.post("/api/v1/journals/manual", json=journal_payload)
    assert rejected.status_code == 422
    assert rejected.get_json()["message"] == "fiscal_period_closed"

    reopened = admin.post(
        f"/api/v1/company/fiscal-periods/{period_id}/reopen"
    )
    assert reopened.status_code == 200, reopened.get_json()
    after_reopen = admin.post("/api/v1/journals/manual", json=journal_payload)
    assert after_reopen.status_code == 201, after_reopen.get_json()
