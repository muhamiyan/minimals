"""Templates domain tests — journal template CRUD, lines, tags, preferences."""
from __future__ import annotations

from app.templates.models import JournalTemplate
from framework.extensions import db


def test_install_default_templates_is_idempotent(admin):
    assert (
        admin.get("/api/v1/templates/defaults/status").get_json()
        == {"applied": False}
    )
    first = admin.post("/api/v1/templates/defaults/apply")
    assert first.status_code == 200
    assert first.get_json() == {"templatesCreated": 14, "templatesSkipped": 0}
    assert (
        admin.get("/api/v1/templates/defaults/status").get_json()
        == {"applied": True}
    )
    second = admin.post("/api/v1/templates/defaults/apply")
    assert second.get_json() == {"templatesCreated": 0, "templatesSkipped": 14}

    items = admin.get("/api/v1/templates?perPage=100").get_json()["items"]
    assert len(items) == 14
    assert all(item["isSystem"] for item in items)

    cashier = next(item for item in items if item["name"] == "Penjualan Kasir")
    lines = admin.get(f"/api/v1/templates/{cashier['id']}").get_json()["lines"]
    assert [
        (line["lineOrder"], line["position"], line["formula"], line["accountHint"])
        for line in lines
    ] == [
        (1, "DEBIT", "amount", "BANK"),
        (2, "CREDIT", "revenueAmount", "PENDAPATAN"),
    ]
    assert all(line.get("accountId") is None for line in lines)

    blocked = admin.patch(
        f"/api/v1/templates/{cashier['id']}", json={"description": "diubah"}
    )
    assert blocked.status_code == 422
    assert blocked.get_json()["message"] == "system_template_not_editable"


def test_default_template_posts_without_manual_account_mapping(admin):
    applied = admin.post("/api/v1/coa/accounts/defaults/apply")
    assert applied.status_code == 200, applied.get_json()

    items = admin.get(
        "/api/v1/templates", query_string={"perPage": 100}
    ).get_json()["items"]
    rent = next(item for item in items if item["name"] == "Bayar Sewa")
    detail = admin.get(f"/api/v1/templates/{rent['id']}").get_json()
    assert all(line.get("accountId") for line in detail["lines"])

    created = admin.post(
        "/api/v1/transactions",
        json={
            "templateId": rent["id"],
            "transactionDate": "2026-01-15",
            "amount": "1000000",
            "description": "Bayar sewa tanpa mapping manual",
        },
    )
    assert created.status_code == 201, created.get_json()
    posted = admin.post(
        f"/api/v1/transactions/{created.get_json()['id']}/post"
    )
    assert posted.status_code == 200, posted.get_json()
    entries = posted.get_json()["entries"]
    assert [entry["accountCode"] for entry in entries] == [
        "6110",
        "1110",
    ]


def _template_payload(name="Pembelian Persediaan", **overrides):
    payload = {
        "name": name,
        "category": "EXPENSE",
        "cashFlowCategory": "OPERATING",
        "templateType": "SIMPLE",
        "description": "Template pembelian",
        "keywords": ["pembelian", "persediaan"],
        "lines": [
            {
                "lineOrder": 1,
                "position": "DEBIT",
                "formula": "amount",
                "accountHint": "PERSEDIAAN",
            },
            {
                "lineOrder": 2,
                "position": "CREDIT",
                "formula": "amount",
                "accountHint": "BANK",
            },
        ],
    }
    payload.update(overrides)
    return payload


def _create_template(admin, **overrides):
    response = admin.post("/api/v1/templates", json=_template_payload(**overrides))
    assert response.status_code == 201, response.get_json()
    return response.get_json()


def test_create_template_with_lines(admin):
    data = _create_template(admin)
    assert data["name"] == "Pembelian Persediaan"
    assert data["category"] == "EXPENSE"
    assert data["templateType"] == "SIMPLE"
    assert data["isSystem"] is False
    assert data["usageCount"] == 0
    assert len(data["lines"]) == 2
    assert data["lines"][0]["lineOrder"] == 1
    assert data["lines"][0]["position"] == "DEBIT"
    assert data["lines"][0]["formula"] == "amount"
    assert data["lines"][0]["accountHint"] == "PERSEDIAAN"
    assert data["lines"][0].get("accountId") is None


def test_create_template_duplicate_name(admin):
    _create_template(admin)
    response = admin.post("/api/v1/templates", json=_template_payload())
    assert response.status_code == 409
    assert response.get_json()["message"] == "template_name_taken"


def test_create_template_requires_lines(admin):
    response = admin.post(
        "/api/v1/templates", json=_template_payload(lines=[])
    )
    assert response.status_code == 400
    assert response.get_json()["message"] == "template_requires_lines"


def test_create_template_duplicate_line_order(admin):
    response = admin.post(
        "/api/v1/templates",
        json=_template_payload(
            lines=[
                {"lineOrder": 1, "position": "DEBIT"},
                {"lineOrder": 1, "position": "CREDIT"},
            ]
        ),
    )
    assert response.status_code == 400
    assert response.get_json()["message"] == "duplicate_line_order"


def test_create_template_line_header_account_rejected(admin):
    """Akun header (grup) tidak bisa di-post ke jurnal."""
    header = admin.post(
        "/api/v1/coa/accounts",
        json={
            "accountCode": "1.1",
            "name": "Harta Lancar",
            "accountType": "ASSET",
            "normalBalance": "DEBIT",
            "isHeader": True,
        },
    ).get_json()
    response = admin.post(
        "/api/v1/templates",
        json=_template_payload(
            lines=[
                {
                    "lineOrder": 1,
                    "position": "DEBIT",
                    "formula": "amount",
                    "accountId": header["id"],
                },
                {"lineOrder": 2, "position": "CREDIT", "accountHint": "BANK"},
            ],
        ),
    )
    assert response.status_code == 422
    assert response.get_json()["message"] == "account_not_postable"


def test_create_template_is_system_ignored(admin):
    data = _create_template(admin, isSystem=True)
    assert data["isSystem"] is False


def _make_system(admin, app, template_id: str) -> None:
    with app.app_context():
        record = db.session.get(
            JournalTemplate, template_id
        )
        record.is_system = True
        db.session.commit()


def test_update_system_template_rejected(admin, app):
    template = _create_template(admin)
    _make_system(admin, app, template["id"])
    response = admin.patch(
        f"/api/v1/templates/{template['id']}", json={"description": "x"}
    )
    assert response.status_code == 422
    assert response.get_json()["message"] == "system_template_not_editable"


def test_delete_system_template_rejected(admin, app):
    template = _create_template(admin)
    _make_system(admin, app, template["id"])
    response = admin.delete(f"/api/v1/templates/{template['id']}")
    assert response.status_code == 422
    assert response.get_json()["message"] == "system_template_not_deletable"


def test_delete_template_used_in_transaction_blocked(admin):
    """Template masih dipakai transaksi (draft) → delete ditolak.

    FK ke template SET NULL: draft kehilangan template-nya
    (tidak bisa di-post) dan mapping akun per-line terhapus
    cascade di production.
    """
    account_debit = admin.post(
        "/api/v1/coa/accounts",
        json={
            "accountCode": "1.1.50",
            "name": "Persediaan",
            "accountType": "ASSET",
            "normalBalance": "DEBIT",
        },
    ).get_json()
    account_credit = admin.post(
        "/api/v1/coa/accounts",
        json={
            "accountCode": "1.1.51",
            "name": "Kas Bank",
            "accountType": "ASSET",
            "normalBalance": "DEBIT",
        },
    ).get_json()
    template = _create_template(
        admin,
        lines=[
            {
                "lineOrder": 1,
                "position": "DEBIT",
                "formula": "amount",
                "accountId": account_debit["id"],
            },
            {
                "lineOrder": 2,
                "position": "CREDIT",
                "formula": "amount",
                "accountId": account_credit["id"],
            },
        ],
    )
    response = admin.post(
        "/api/v1/transactions",
        json={
            "templateId": template["id"],
            "transactionDate": "2026-01-15",
            "amount": "1000000",
            "description": "Transaksi uji",
        },
    )
    assert response.status_code == 201, response.get_json()

    response = admin.delete(f"/api/v1/templates/{template['id']}")
    assert response.status_code == 409
    assert response.get_json()["message"] == "template_used_in_transaction"


def test_update_used_template_lines_in_place_allowed(admin):
    account_debit = admin.post(
        "/api/v1/coa/accounts",
        json={
            "accountCode": "1.1.52",
            "name": "Persediaan Edit",
            "accountType": "ASSET",
            "normalBalance": "DEBIT",
        },
    ).get_json()
    account_credit = admin.post(
        "/api/v1/coa/accounts",
        json={
            "accountCode": "1.1.53",
            "name": "Kas Edit",
            "accountType": "ASSET",
            "normalBalance": "DEBIT",
        },
    ).get_json()
    template = _create_template(
        admin,
        name="Template Dipakai Edit",
        lines=[
            {
                "lineOrder": 1,
                "position": "DEBIT",
                "formula": "amount",
                "accountId": account_debit["id"],
            },
            {
                "lineOrder": 2,
                "position": "CREDIT",
                "formula": "amount",
                "accountId": account_credit["id"],
            },
        ],
    )
    created = admin.post(
        "/api/v1/transactions",
        json={
            "templateId": template["id"],
            "transactionDate": "2026-01-15",
            "amount": "1000",
            "description": "Transaksi uji edit template",
        },
    )
    assert created.status_code == 201, created.get_json()

    response = admin.patch(
        f"/api/v1/templates/{template['id']}",
        json={
            "description": "Diubah",
            "lines": [
                {
                    "lineOrder": 1,
                    "position": "DEBIT",
                    "formula": "amount * 2",
                    "description": "Debit baru",
                    "accountId": account_debit["id"],
                },
                {
                    "lineOrder": 2,
                    "position": "CREDIT",
                    "formula": "amount * 2",
                    "accountId": account_credit["id"],
                },
            ],
        },
    )
    assert response.status_code == 200, response.get_json()
    body = response.get_json()
    assert body["description"] == "Diubah"
    assert body["lines"][0]["formula"] == "amount * 2"
    assert body["lines"][0]["description"] == "Debit baru"


def test_template_reads_open_writes_require_admin(member):
    assert member.get("/api/v1/templates").status_code == 200
    assert member.post(
        "/api/v1/templates", json=_template_payload()
    ).status_code == 403
