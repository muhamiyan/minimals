"""COA domain tests — chart of accounts CRUD, tree, guards."""
from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from app.transactions.models import JournalEntry, Transaction
from framework.extensions import db


def _root_payload(code="1.1.01", **overrides):
    payload = {
        "accountCode": code,
        "name": "Kas",
        "accountType": "ASSET",
        "normalBalance": "DEBIT",
    }
    payload.update(overrides)
    return payload


def _child_payload(parent_id, code="1.1.02", **overrides):
    payload = {
        "accountCode": code,
        "name": "Bank BCA",
        "accountType": "ASSET",
        "normalBalance": "DEBIT",
        "parentId": parent_id,
    }
    payload.update(overrides)
    return payload


def test_create_root_account(admin):
    response = admin.post("/api/v1/coa/accounts", json=_root_payload())
    assert response.status_code == 201
    data = response.get_json()
    assert data["accountCode"] == "1.1.01"
    assert data["accountType"] == "ASSET"
    assert data["normalBalance"] == "DEBIT"
    assert data.get("parentId") is None
    assert data["level"] == 1
    assert data["isHeader"] is False
    assert data["active"] is True
    assert data["id"]


def test_create_duplicate_code_conflict(admin):
    admin.post("/api/v1/coa/accounts", json=_root_payload())
    response = admin.post("/api/v1/coa/accounts", json=_root_payload())
    assert response.status_code == 409
    assert response.get_json()["message"] == "account_code_taken"


@pytest.mark.skip(reason="products domain belum diporting")
def test_delete_account_linked_to_product_blocked(admin):
    """Akun dipakai sebagai link GL produk (SET NULL) → delete ditolak."""
    account = admin.post(
        "/api/v1/coa/accounts", json=_root_payload(code="1.1.60")
    ).get_json()
    response = admin.post(
        "/api/v1/products",
        json={
            "code": "PROD-GL-001",
            "name": "Produk Terlink",
            "unit": "pcs",
            "costingMethod": "WEIGHTED_AVERAGE",
            "trackInventory": True,
            "minimumStock": "0",
            "sellingPrice": "1000",
            "inventoryAccountId": account["id"],
        },
    )
    assert response.status_code == 201, response.get_json()
    response = admin.delete(f"/api/v1/coa/accounts/{account['id']}")
    assert response.status_code == 409
    assert response.get_json()["message"] == "account_used_in_reference"


def test_delete_account_linked_to_default_cash_blocked(admin):
    """Akun kas default (SET NULL) → delete ditolak."""
    account = admin.post(
        "/api/v1/coa/accounts", json=_root_payload(code="1.1.61")
    ).get_json()
    response = admin.patch(
        "/api/v1/company",
        json={"defaultCashAccountId": account["id"]},
    )
    assert response.status_code == 200, response.get_json()
    response = admin.delete(f"/api/v1/coa/accounts/{account['id']}")
    assert response.status_code == 409
    assert response.get_json()["message"] == "account_used_in_reference"


@pytest.mark.skip(reason="products domain belum diporting")
def test_inactive_account_cannot_be_linked(admin):
    account = admin.post(
        "/api/v1/coa/accounts", json=_root_payload(code="1.1.62")
    ).get_json()
    response = admin.patch(
        f"/api/v1/coa/accounts/{account['id']}", json={"active": False}
    )
    assert response.status_code == 200, response.get_json()
    response = admin.post(
        "/api/v1/products",
        json={
            "code": "PROD-INACTIVE-001",
            "name": "Produk Akun Nonaktif",
            "unit": "pcs",
            "costingMethod": "WEIGHTED_AVERAGE",
            "trackInventory": True,
            "minimumStock": "0",
            "sellingPrice": "1000",
            "inventoryAccountId": account["id"],
        },
    )
    assert response.status_code == 422
    assert response.get_json()["message"] == "account_inactive"


def test_create_child_missing_parent(admin):
    response = admin.post(
        "/api/v1/coa/accounts",
        json=_child_payload("00000000-0000-0000-0000-000000000000"),
    )
    assert response.status_code == 404
    assert response.get_json()["message"] == "parent_account_not_found"


def test_update_parent_recomputes_descendant_levels(admin):
    root = admin.post("/api/v1/coa/accounts", json=_root_payload()).get_json()
    child = admin.post(
        "/api/v1/coa/accounts", json=_child_payload(root["id"])
    ).get_json()
    assert child["level"] == 2

    other = admin.post(
        "/api/v1/coa/accounts", json=_root_payload(code="2.1.01", name="Hutang")
    ).get_json()
    response = admin.patch(
        f"/api/v1/coa/accounts/{child['id']}", json={"parentId": other["id"]}
    )
    assert response.status_code == 200
    assert response.get_json()["level"] == 2

    detail = admin.get(f"/api/v1/coa/accounts/{child['id']}").get_json()
    assert detail["parentId"] == other["id"]


def test_update_cannot_be_own_parent(admin):
    created = admin.post(
        "/api/v1/coa/accounts", json=_root_payload()
    ).get_json()
    response = admin.patch(
        f"/api/v1/coa/accounts/{created['id']}",
        json={"parentId": created["id"]},
    )
    assert response.status_code == 409
    assert response.get_json()["message"] == "account_cannot_be_own_parent"


def test_delete_account_with_children_conflict(admin):
    root = admin.post("/api/v1/coa/accounts", json=_root_payload()).get_json()
    admin.post("/api/v1/coa/accounts", json=_child_payload(root["id"]))
    response = admin.delete(f"/api/v1/coa/accounts/{root['id']}")
    assert response.status_code == 409
    assert response.get_json()["message"] == "account_has_children"


def test_delete_account_used_by_template_line_conflict(admin):
    account = admin.post(
        "/api/v1/coa/accounts", json=_root_payload()
    ).get_json()
    admin.post(
        "/api/v1/templates",
        json={
            "name": "Pembelian Persediaan",
            "category": "EXPENSE",
            "lines": [
                {"lineOrder": 1, "position": "DEBIT", "accountId": account["id"]},
                {"lineOrder": 2, "position": "CREDIT", "accountHint": "BANK"},
            ],
        },
    )
    response = admin.delete(f"/api/v1/coa/accounts/{account['id']}")
    assert response.status_code == 409
    assert response.get_json()["message"] == "account_used_by_template"


def test_coa_reads_open_writes_require_admin(member):
    assert member.get("/api/v1/coa/accounts").status_code == 200
    assert member.get("/api/v1/coa/accounts/tree").status_code == 200
    assert member.post(
        "/api/v1/coa/accounts", json=_root_payload()
    ).status_code == 403


def test_update_parent_to_descendant_cycle_rejected(admin):
    root = admin.post(
        "/api/v1/coa/accounts", json=_root_payload()
    ).get_json()
    child = admin.post(
        "/api/v1/coa/accounts", json=_child_payload(root["id"])
    ).get_json()
    response = admin.patch(
        f"/api/v1/coa/accounts/{root['id']}",
        json={"parentId": child["id"]},
    )
    assert response.status_code == 409
    assert (
        response.get_json()["message"] == "account_cycle_detected"
    )


def _coa_counterpart(admin) -> dict:
    return admin.post(
        "/api/v1/coa/accounts",
        json=_root_payload(
            code="2.1.01",
            name="Hutang",
            accountType="LIABILITY",
            normalBalance="CREDIT",
        ),
    ).get_json()


def test_delete_account_used_in_journal_rejected(admin, app):
    account = admin.post(
        "/api/v1/coa/accounts", json=_root_payload()
    ).get_json()
    with app.app_context():
        transaction = Transaction(
            transaction_number="TRX-2026-0001",
            transaction_date=date(2026, 10, 1),
            amount=Decimal("100000"),
            description="Jurnal langsung",
            status="POSTED",
            posted_at=datetime.now(UTC),
        )
        db.session.add(transaction)
        db.session.flush()
        db.session.add(
            JournalEntry(
                journal_number="JE-TRX-2026-0001",
                transaction_id=transaction.id,
                account_id=account["id"],
                debit_amount=Decimal("100000"),
                credit_amount=Decimal("0"),
            )
        )
        db.session.commit()
    response = admin.delete(f"/api/v1/coa/accounts/{account['id']}")
    assert response.status_code == 409
    assert (
        response.get_json()["message"] == "account_used_in_journal"
    )


def test_update_structure_of_account_used_in_journal_rejected(admin, app):
    account = admin.post(
        "/api/v1/coa/accounts", json=_root_payload(code="1.1.63")
    ).get_json()
    with app.app_context():
        transaction = Transaction(
            transaction_number="TRX-2026-0002",
            transaction_date=date(2026, 10, 1),
            amount=Decimal("50000"),
            description="Jurnal langsung",
            status="POSTED",
            posted_at=datetime.now(UTC),
        )
        db.session.add(transaction)
        db.session.flush()
        db.session.add(
            JournalEntry(
                journal_number="JE-TRX-2026-0002",
                transaction_id=transaction.id,
                account_id=account["id"],
                debit_amount=Decimal("50000"),
                credit_amount=Decimal("0"),
            )
        )
        db.session.commit()
    response = admin.patch(
        f"/api/v1/coa/accounts/{account['id']}",
        json={"accountType": "LIABILITY"},
    )
    assert response.status_code == 409
    assert response.get_json()["message"] == "account_in_use"


def test_delete_account_used_in_mapping_rejected(admin):
    account = admin.post(
        "/api/v1/coa/accounts", json=_root_payload()
    ).get_json()
    counterpart = _coa_counterpart(admin)
    template = admin.post(
        "/api/v1/templates",
        json={
            "name": "Jurnal Manual",
            "category": "EXPENSE",
            "lines": [
                {
                    "lineOrder": 1,
                    "position": "DEBIT",
                    "formula": "amount",
                    "accountId": counterpart["id"],
                },
            ],
        },
    ).get_json()
    admin.post(
        "/api/v1/transactions",
        json={
            "templateId": template["id"],
            "transactionDate": "2026-10-01",
            "amount": "100000",
            "description": "Draft terpetakan",
            "accountMappings": [
                {
                    "templateLineId": template["lines"][0]["id"],
                    "accountId": account["id"],
                },
            ],
        },
    )
    response = admin.delete(f"/api/v1/coa/accounts/{account['id']}")
    assert response.status_code == 409
    assert (
        response.get_json()["message"] == "account_used_in_mapping"
    )
def test_default_coa_seed_numbering_is_consistent():
    from app.coa.defaults import DEFAULT_COA, HEADER_CODES
    from app.company.bridge_defaults import BRIDGE_DEFAULTS
    from app.templates.defaults import DEFAULT_TEMPLATES

    codes = [row[0] for row in DEFAULT_COA]
    assert len(codes) == 44
    assert len(set(codes)) == 44
    by_code = {row[0]: row for row in DEFAULT_COA}
    for code, _name, _type, parent_code, _balance, _permanent in DEFAULT_COA:
        assert len(code) == 4 and code.isdigit(), code
        assert code.endswith("0"), code
        if parent_code is not None:
            assert parent_code in by_code
    for field, (code, account_type) in BRIDGE_DEFAULTS.items():
        row = by_code.get(code)
        assert row is not None, field
        assert row[2] == account_type, field
        assert code not in HEADER_CODES, field
    for spec in DEFAULT_TEMPLATES:
        for line in spec[-1]:
            account_code = line[5]
            if spec[0] == "Jurnal Manual":
                assert account_code is None
                continue
            assert account_code is not None, spec[0]
            assert account_code in by_code, spec[0]
            assert account_code not in HEADER_CODES, spec[0]


def test_erpnext_template_seeds_map_to_seed_accounts():
    from app.coa.erpnext_defaults import (
        ERPNEXT_COA,
        ERPNEXT_INDONESIA_COA,
    )
    from app.templates.defaults import TEMPLATE_SEEDS

    for seed_key, rows in [
        ("erpnext-templates", ERPNEXT_COA),
        ("erpnext-id-templates", ERPNEXT_INDONESIA_COA),
    ]:
        by_code = {row[0]: row for row in rows}
        for spec in TEMPLATE_SEEDS[seed_key]:
            manual = spec[0].endswith("Jurnal Manual")
            for line in spec[-1]:
                account_code = line[5]
                if manual:
                    assert account_code is None
                    continue
                assert account_code is not None, spec[0]
                account = by_code.get(account_code)
                assert account is not None, (seed_key, spec[0], account_code)
                assert account[6] is False, (seed_key, spec[0], account_code)

    hpp = next(
        row for row in ERPNEXT_INDONESIA_COA if row[0] == "4210.000"
    )
    assert hpp[2] == "EXPENSE"
    assert hpp[4] == "DEBIT"


def test_apply_default_creates_full_tree_on_empty_db(admin):
    response = admin.post("/api/v1/coa/accounts/defaults/apply")
    assert response.status_code == 200
    data = response.get_json()
    assert data["created"] == 44
    assert data["skipped"] == 0
    assert data["bridgesFilled"] == 9

    tree = admin.get("/api/v1/coa/accounts/tree").get_json()["items"]
    assert [root["accountCode"] for root in tree] == [
        "1000", "2000", "3000", "4000", "5000", "6000", "7000", "8000",
    ]
    assert tree[0]["name"] == "ASET"
    assert tree[0]["isHeader"] is True

    kas = next(a for a in tree[0]["children"][0]["children"] if a["accountCode"] == "1110")
    assert kas["name"] == "Kas"
    assert kas["isHeader"] is False
    assert admin.get("/api/v1/coa/accounts/defaults/status").get_json() == {
        "canApply": True,
        "applied": True,
    }


def test_next_child_code_follows_erpnext_numbering(admin):
    root = admin.post(
        "/api/v1/coa/accounts",
        json=_root_payload(code="1000", name="Aset"),
    ).get_json()
    group = admin.post(
        "/api/v1/coa/accounts",
        json=_child_payload(root["id"], code="1100", name="Aset Lancar"),
    ).get_json()
    next_code = admin.get(
        "/api/v1/coa/accounts/next-code",
        query_string={"parentId": group["id"]},
    )
    assert next_code.status_code == 200
    assert next_code.get_json() == {"accountCode": "1110"}

    admin.post(
        "/api/v1/coa/accounts",
        json=_child_payload(group["id"], code="1110", name="Kas"),
    )
    admin.post(
        "/api/v1/coa/accounts",
        json=_child_payload(group["id"], code="1120", name="Bank"),
    )
    next_code = admin.get(
        "/api/v1/coa/accounts/next-code",
        query_string={"parentId": group["id"]},
    )
    assert next_code.get_json() == {"accountCode": "1130"}


def test_next_child_code_requires_parent(admin):
    response = admin.get("/api/v1/coa/accounts/next-code")
    assert response.status_code == 400
    assert response.get_json()["message"] == "parent_account_required"


def test_apply_default_second_run_skips_everything(admin):
    first = admin.post("/api/v1/coa/accounts/defaults/apply").get_json()
    assert first == {
        "created": 44,
        "skipped": 0,
        "bridgesFilled": 9,
        "templatesCreated": 14,
        "templatesSkipped": 0,
    }
    second = admin.post("/api/v1/coa/accounts/defaults/apply").get_json()
    assert second == {
        "created": 0,
        "skipped": 44,
        "bridgesFilled": 0,
        "templatesCreated": 0,
        "templatesSkipped": 14,
    }


def test_apply_default_does_not_overwrite_filled_bridge(admin):
    custom = _root_payload(code="1.1.90", name="Piutang Custom")
    custom_id = admin.post("/api/v1/coa/accounts", json=custom).get_json()["id"]
    admin.patch("/api/v1/company", json={"receivableAccountId": custom_id})

    data = admin.post("/api/v1/coa/accounts/defaults/apply").get_json()
    assert data["bridgesFilled"] == 8

    config = admin.get("/api/v1/company").get_json()
    assert config["receivableAccountId"] == custom_id
    assert config["payableAccountId"] is not None


def test_default_apply_blocked_when_journal_activity_exists(admin, app):
    account = admin.post("/api/v1/coa/accounts", json=_root_payload()).get_json()
    with app.app_context():
        transaction = Transaction(
            transaction_number="TRX-2026-0101",
            transaction_date=date(2026, 10, 1),
            amount=Decimal("100000"),
            description="Jurnal langsung",
            status="POSTED",
            posted_at=datetime.now(UTC),
        )
        db.session.add(transaction)
        db.session.flush()
        db.session.add(
            JournalEntry(
                journal_number="JE-TRX-2026-0101",
                transaction_id=transaction.id,
                account_id=account["id"],
                debit_amount=Decimal("100000"),
                credit_amount=Decimal("0"),
            )
        )
        db.session.commit()

    assert admin.get("/api/v1/coa/accounts/defaults/status").get_json() == {
        "canApply": False,
        "applied": False,
    }
    response = admin.post("/api/v1/coa/accounts/defaults/apply")
    assert response.status_code == 409
    assert response.get_json()["message"] == "coa_in_use"
