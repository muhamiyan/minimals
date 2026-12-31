"""Import Wizard — presets, bulk account import, bulk template import."""
from __future__ import annotations

import pytest


def _account_row(code, name, type_="ASSET", normal="DEBIT", **overrides):
    row = {
        "accountCode": code,
        "name": name,
        "accountType": type_,
        "normalBalance": normal,
    }
    row.update(overrides)
    return row


def test_import_presets_admin_only(app, admin, member):
    coa = admin.get("/api/v1/imports/presets/default-coa")
    assert coa.status_code == 200, coa.get_json()
    body = coa.get_json()
    assert body["type"] == "accounts"
    assert any(row["accountCode"] == "1110" for row in body["rows"])
    assert all("parentCode" in row for row in body["rows"])

    templates = admin.get("/api/v1/imports/presets/default-templates")
    assert templates.status_code == 200, templates.get_json()
    tbody = templates.get_json()
    assert tbody["type"] == "templates"
    assert any(row["name"] == "Penjualan Kasir" for row in tbody["rows"])
    assert all("lineOrder" in row for row in tbody["rows"])

    erpnext = admin.get("/api/v1/imports/presets/erpnext-coa")
    assert erpnext.status_code == 200, erpnext.get_json()
    assert any(
        row["accountCode"] == "1100.1600"
        for row in erpnext.get_json()["rows"]
    )

    erpnext_id = admin.get("/api/v1/imports/presets/erpnext-id-coa")
    assert erpnext_id.status_code == 200, erpnext_id.get_json()
    assert any(
        row["accountCode"] == "1111.000"
        for row in erpnext_id.get_json()["rows"]
    )

    for key, prefix in [
        ("erpnext-templates", "ERPNext Standard - "),
        ("erpnext-id-templates", "ERPNext Indonesia - "),
    ]:
        response = admin.get(f"/api/v1/imports/presets/{key}")
        assert response.status_code == 200, response.get_json()
        body = response.get_json()
        assert body["type"] == "templates"
        assert any(
            row["name"] == f"{prefix}Penjualan Kasir"
            for row in body["rows"]
        )
        manual = [
            row
            for row in body["rows"]
            if row["name"] == f"{prefix}Jurnal Manual"
        ]
        assert len(manual) == 2
        assert all(row["accountCode"] == "" for row in manual)
        assert all(
            row["accountCode"]
            for row in body["rows"]
            if row["name"] != f"{prefix}Jurnal Manual"
        )

    assert (
        admin.get("/api/v1/imports/presets/unknown").status_code
        == 404
    )
    assert (
        member.get("/api/v1/imports/presets/default-coa").status_code
        == 403
    )
    assert (
        member.post(
            "/api/v1/imports/accounts",
            json={"rows": [_account_row("1.1.90", "Kas Member")]},
        ).status_code
        == 403
    )


@pytest.mark.parametrize(
    "preset_key",
    ["erpnext-coa", "erpnext-id-coa"],
)
def test_erpnext_presets_import_all_rows(admin, preset_key):
    preset = admin.get(
        f"/api/v1/imports/presets/{preset_key}"
    ).get_json()
    response = admin.post(
        "/api/v1/imports/accounts",
        json={"rows": preset["rows"]},
    )
    assert response.status_code == 200, response.get_json()
    body = response.get_json()
    assert body["failed"] == []
    assert len(body["success"]) == len(preset["rows"])


@pytest.mark.parametrize(
    ("coa_key", "template_key", "prefix"),
    [
        ("erpnext-coa", "erpnext-templates", "ERPNext Standard - "),
        (
            "erpnext-id-coa",
            "erpnext-id-templates",
            "ERPNext Indonesia - ",
        ),
    ],
)
def test_erpnext_template_seed_maps_all_default_accounts(
    admin, coa_key, template_key, prefix
):
    coa = admin.get(f"/api/v1/imports/presets/{coa_key}").get_json()
    accounts = admin.post(
        "/api/v1/imports/accounts",
        json={"rows": coa["rows"]},
    )
    assert accounts.status_code == 200, accounts.get_json()
    applied = admin.post(
        "/api/v1/templates/defaults/apply",
        json={"preset": template_key},
    )
    assert applied.status_code == 200, applied.get_json()
    assert applied.get_json() == {
        "templatesCreated": 14,
        "templatesSkipped": 0,
    }

    items = admin.get(
        "/api/v1/templates", query_string={"perPage": 100}
    ).get_json()["items"]
    assert len(items) == 14
    assert all(item["name"].startswith(prefix) for item in items)
    for item in items:
        detail = admin.get(
            f"/api/v1/templates/{item['id']}"
        ).get_json()
        if detail["name"] == f"{prefix}Jurnal Manual":
            assert all(
                line.get("accountId") is None for line in detail["lines"]
            )
            continue
        assert all(
            line.get("accountId") for line in detail["lines"]
        ), detail["name"]


def test_template_seed_reconciles_accounts_installed_later(admin):
    first = admin.post("/api/v1/templates/defaults/apply")
    assert first.status_code == 200, first.get_json()
    assert first.get_json()["templatesCreated"] == 14

    coa = admin.post("/api/v1/coa/accounts/defaults/apply")
    assert coa.status_code == 200, coa.get_json()

    items = admin.get(
        "/api/v1/templates", query_string={"perPage": 100}
    ).get_json()["items"]
    cashier = next(
        item for item in items if item["name"] == "Penjualan Kasir"
    )
    detail = admin.get(
        f"/api/v1/templates/{cashier['id']}"
    ).get_json()
    assert all(line.get("accountId") for line in detail["lines"])


def test_import_accounts_with_parent_and_row_failure(admin):
    response = admin.post(
        "/api/v1/imports/accounts",
        json={
            "rows": [
                _account_row("1.1.70", "Kas Import"),
                _account_row(
                    "1.1.71",
                    "Kas Import Anak",
                    parentCode="1.1.70",
                ),
                _account_row("1.1.72", "Saldo Awal", "ASSET"),
                _account_row("1.1.70", "Duplikat"),
                _account_row("bad code", "Kode Salah"),
            ]
        },
    )
    assert response.status_code == 200, response.get_json()
    body = response.get_json()
    assert len(body["success"]) == 3
    assert len(body["failed"]) == 2
    assert body["failed"][0]["message"] == "account_code_taken"
    assert body["failed"][0]["rows"] == [3]
    assert body["failed"][1]["message"] == "account_code_invalid_account_code"
    assert body["failed"][1]["rows"] == [4]

    accounts = admin.get(
        "/api/v1/coa/accounts", query_string={"per_page": 100}
    ).get_json()["items"]
    by_code = {item["accountCode"]: item for item in accounts}
    assert by_code["1.1.71"]["parentId"] == by_code["1.1.70"]["id"]


def test_import_accounts_resolves_parent_later_in_batch(admin):
    response = admin.post(
        "/api/v1/imports/accounts",
        json={
            "rows": [
                _account_row(
                    "1.1.75",
                    "Kas Anak",
                    parentCode="1.1.74",
                ),
                _account_row("1.1.74", "Kas Induk"),
            ]
        },
    )
    assert response.status_code == 200, response.get_json()
    body = response.get_json()
    assert len(body["success"]) == 2
    assert body["failed"] == []
    accounts = admin.get(
        "/api/v1/coa/accounts", query_string={"per_page": 100}
    ).get_json()["items"]
    by_code = {item["accountCode"]: item for item in accounts}
    assert by_code["1.1.75"]["parentId"] == by_code["1.1.74"]["id"]


def test_import_templates_groups_lines_and_reports_failures(admin):
    admin.post(
        "/api/v1/imports/accounts",
        json={
            "rows": [
                _account_row("1.1.80", "Kas Template"),
                _account_row(
                    "4.1.80",
                    "Pendapatan Template",
                    "REVENUE",
                    "CREDIT",
                ),
            ]
        },
    )
    response = admin.post(
        "/api/v1/imports/templates",
        json={
            "rows": [
                {
                    "name": "Penjualan Import",
                    "category": "INCOME",
                    "templateType": "SIMPLE",
                    "lineOrder": "1",
                    "position": "DEBIT",
                    "formula": "amount",
                    "lineDescription": "Kas masuk",
                    "accountCode": "1.1.80",
                },
                {
                    "name": "Penjualan Import",
                    "category": "INCOME",
                    "templateType": "SIMPLE",
                    "lineOrder": "2",
                    "position": "CREDIT",
                    "formula": "amount",
                    "lineDescription": "Pendapatan",
                    "accountCode": "4.1.80",
                },
                {
                    "name": "Template Tanpa Akun",
                    "category": "INCOME",
                    "lineOrder": "1",
                    "position": "DEBIT",
                    "formula": "amount",
                    "accountCode": "99.99",
                },
            ]
        },
    )
    assert response.status_code == 200, response.get_json()
    body = response.get_json()
    assert body["success"] == ["Penjualan Import"]
    assert len(body["failed"]) == 1
    assert body["failed"][0]["name"] == "Template Tanpa Akun"
    assert body["failed"][0]["message"].startswith("account_not_found_row_")
    assert body["failed"][0]["rows"] == [2]

    templates = admin.get(
        "/api/v1/templates", query_string={"per_page": 100}
    ).get_json()["items"]
    imported = next(t for t in templates if t["name"] == "Penjualan Import")
    detail = admin.get(f"/api/v1/templates/{imported['id']}").get_json()
    assert len(detail["lines"]) == 2
    assert detail["lines"][0]["formula"] == "amount"


def test_import_requires_rows(admin):
    response = admin.post("/api/v1/imports/accounts", json={})
    assert response.status_code == 400
    assert response.get_json()["message"] == "rows_required"
