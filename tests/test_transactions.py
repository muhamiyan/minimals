"""Transactions domain tests — transaction engine, formula, balancer,
manual journal, sequences, GL."""
from __future__ import annotations

from decimal import Decimal

import pytest
from sqlalchemy import select

from app.transactions.balancer import absorb_rounding_residual
from app.transactions.formula import FormulaEvaluator
from app.transactions.models import (
    JournalEntry,
    Transaction,
    TransactionSequence,
)
from framework.exceptions import ValidationFailed
from framework.extensions import db


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def _account_payload(
    code="1.1.01",
    name="Kas",
    account_type="ASSET",
    normal_balance="DEBIT",
    **overrides,
):
    payload = {
        "accountCode": code,
        "name": name,
        "accountType": account_type,
        "normalBalance": normal_balance,
    }
    payload.update(overrides)
    return payload


def _create_account(client, **kwargs) -> dict:
    response = client.post(
        "/api/v1/coa/accounts", json=_account_payload(**kwargs)
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()


def _template_payload(name="Jurnal Uji", **overrides):
    payload = {
        "name": name,
        "category": "EXPENSE",
        "lines": [
            {"lineOrder": 1, "position": "DEBIT", "formula": "amount"},
            {"lineOrder": 2, "position": "CREDIT", "formula": "amount"},
        ],
    }
    payload.update(overrides)
    return payload


def _create_template(client, **kwargs) -> dict:
    response = client.post(
        "/api/v1/templates", json=_template_payload(**kwargs)
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()


def _transaction_payload(template_id=None, **overrides):
    payload = {
        "templateId": template_id,
        "transactionDate": "2026-01-15",
        "amount": "1000000",
        "description": "Transaksi uji",
    }
    payload.update(overrides)
    return payload


def _create_transaction(client, **kwargs) -> dict:
    response = client.post(
        "/api/v1/transactions", json=_transaction_payload(**kwargs)
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()


# ----------------------------------------------------------------------
# FormulaEvaluator (unit)
# ----------------------------------------------------------------------
def test_formula_pass_through():
    assert FormulaEvaluator.evaluate("amount", {"amount": Decimal("100")}) == Decimal("100")


def test_formula_percentage():
    assert FormulaEvaluator.evaluate(
        "amount * 0.11", {"amount": Decimal("1000000")}
    ) == Decimal("110000")


def test_formula_conditional():
    context = {"amount": Decimal("2500000")}
    assert FormulaEvaluator.evaluate(
        "amount > 2000000 ? amount * 0.02 : 0", context
    ) == Decimal("50000")
    assert FormulaEvaluator.evaluate(
        "amount > 2000000 ? amount * 0.02 : 0",
        {"amount": Decimal("1000000")},
    ) == Decimal("0")


def test_formula_invalid_syntax():
    with pytest.raises(ValidationFailed) as exc:
        FormulaEvaluator.evaluate("amount +", {"amount": Decimal("1")})
    assert exc.value.args[0] == "invalid_formula_syntax"


def test_formula_rejects_calls_and_attributes():
    for bad in (
        "amount.toFixed(2)",
        "amount.constructor",
        "amount[0]",
        "__import__('os')",
        "amount if True else (b := 2)",
    ):
        with pytest.raises(ValidationFailed):
            FormulaEvaluator.evaluate(bad, {"amount": Decimal("1")})


def test_formula_division_by_zero():
    with pytest.raises(ValidationFailed) as exc:
        FormulaEvaluator.evaluate("amount / 0", {"amount": Decimal("1")})
    assert exc.value.args[0] == "formula_evaluation_error"


# ----------------------------------------------------------------------
# JournalBalancer (unit)
# ----------------------------------------------------------------------
def _entry(debit="0", credit="0"):
    return JournalEntry(
        id="00000000-0000-0000-0000-000000000000",
        journal_number="JE-2026-0001-01",
        transaction_id="00000000-0000-0000-0000-000000000000",
        account_id="00000000-0000-0000-0000-000000000000",
        debit_amount=Decimal(debit),
        credit_amount=Decimal(credit),
    )


def test_balancer_absorbs_residual_into_derived_credit():
    entries = [
        _entry(debit="100"),  # input line (protected)
        _entry(credit="49"),  # derived
        _entry(credit="50"),  # derived, larger
    ]
    absorb_rounding_residual(
        entries, ["amount", "amount / 2", "amount / 2"]
    )
    assert entries[0].debit_amount == Decimal("100")
    assert entries[1].credit_amount == Decimal("49")
    assert entries[2].credit_amount == Decimal("51")


def test_balancer_skips_large_diff():
    entries = [_entry(debit="100"), _entry(credit="10")]
    absorb_rounding_residual(entries, ["amount", "amount * 0.1"])
    assert entries[1].credit_amount == Decimal("10")


def test_balancer_no_derived_candidate():
    entries = [_entry(debit="101"), _entry(credit="100")]
    absorb_rounding_residual(entries, ["amount", "amount"])
    assert entries[0].debit_amount == Decimal("101")


# ----------------------------------------------------------------------
# Transaction CRUD (API)
# ----------------------------------------------------------------------
def test_create_draft_without_number(admin):
    template = _create_template(admin)
    data = _create_transaction(admin, templateId=template["id"])
    assert data["status"] == "DRAFT"
    assert data.get("transactionNumber") is None
    assert data["transactionDate"] == "2026-01-15"
    assert data["amount"] == "1000000"
    assert data["totalDebit"] == "0"
    assert data["totalCredit"] == "0"
    assert data["entries"] == []


def test_create_unknown_template(admin):
    response = admin.post(
        "/api/v1/transactions",
        json=_transaction_payload("00000000-0000-0000-0000-000000000000"),
    )
    assert response.status_code == 404
    assert response.get_json()["message"] == "template_not_found"


def test_update_posted_rejected(admin):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT"
    )
    template = _create_template(
        admin,
        name="Jurnal Update",
        lines=[
            {"lineOrder": 1, "position": "DEBIT", "formula": "amount", "accountId": account_a["id"]},
            {"lineOrder": 2, "position": "CREDIT", "formula": "amount", "accountId": account_b["id"]},
        ],
    )
    data = _create_transaction(admin, templateId=template["id"])
    admin.post(f"/api/v1/transactions/{data['id']}/post")
    response = admin.patch(
        f"/api/v1/transactions/{data['id']}", json={"description": "X"}
    )
    assert response.status_code == 422
    assert response.get_json()["message"] == "only_draft_can_be_edited"


def test_delete_draft_and_posted_guard(admin):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT"
    )
    template = _create_template(
        admin,
        name="Jurnal Delete",
        lines=[
            {"lineOrder": 1, "position": "DEBIT", "formula": "amount", "accountId": account_a["id"]},
            {"lineOrder": 2, "position": "CREDIT", "formula": "amount", "accountId": account_b["id"]},
        ],
    )
    draft = _create_transaction(admin, templateId=template["id"])
    response = admin.delete(f"/api/v1/transactions/{draft['id']}")
    assert response.status_code == 204

    posted = _create_transaction(admin, templateId=template["id"])
    admin.post(f"/api/v1/transactions/{posted['id']}/post")
    response = admin.delete(f"/api/v1/transactions/{posted['id']}")
    assert response.status_code == 422
    assert response.get_json()["message"] == "only_draft_can_be_deleted"


# ----------------------------------------------------------------------
# Post flow
# ----------------------------------------------------------------------
def test_post_generates_number_and_entries(admin):
    account_a = _create_account(admin, code="1.1.01")
    account_b = _create_account(admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT")
    template_fixed = _create_template(
        admin,
        name="Jurnal Tetap",
        lines=[
            {
                "lineOrder": 1,
                "position": "DEBIT",
                "formula": "amount",
                "accountId": account_a["id"],
            },
            {
                "lineOrder": 2,
                "position": "CREDIT",
                "formula": "amount",
                "accountId": account_b["id"],
            },
        ],
    )
    data = _create_transaction(admin, templateId=template_fixed["id"])
    response = admin.post(f"/api/v1/transactions/{data['id']}/post")
    assert response.status_code == 200
    posted = response.get_json()
    assert posted["status"] == "POSTED"
    assert posted["transactionNumber"] == "TRX-2026-0001"
    assert posted["postedAt"] is not None
    assert len(posted["entries"]) == 2
    assert posted["entries"][0]["journalNumber"] == "JE-2026-0001-01"
    assert posted["entries"][0]["debitAmount"] == "1000000"
    assert posted["entries"][0]["creditAmount"] == "0"
    assert posted["entries"][0]["accountCode"] == account_a["accountCode"]
    assert posted["entries"][1]["journalNumber"] == "JE-2026-0001-02"
    assert posted["entries"][1]["creditAmount"] == "1000000"
    assert posted["totalDebit"] == "1000000"
    assert posted["totalCredit"] == "1000000"


def test_post_twice_rejected(admin):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT"
    )
    template = _create_template(
        admin,
        name="Jurnal Tetap 2",
        lines=[
            {"lineOrder": 1, "position": "DEBIT", "formula": "amount", "accountId": account_a["id"]},
            {"lineOrder": 2, "position": "CREDIT", "formula": "amount", "accountId": account_b["id"]},
        ],
    )
    data = _create_transaction(admin, templateId=template["id"])
    admin.post(f"/api/v1/transactions/{data['id']}/post")
    response = admin.post(f"/api/v1/transactions/{data['id']}/post")
    assert response.status_code == 422
    assert response.get_json()["message"] == "only_draft_can_be_posted"


def test_post_unbalanced_template_rejected(admin):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT"
    )
    template = _create_template(
        admin,
        name="Tidak Balance",
        lines=[
            {"lineOrder": 1, "position": "DEBIT", "formula": "amount", "accountId": account_a["id"]},
            {"lineOrder": 2, "position": "CREDIT", "formula": "amount * 0.5", "accountId": account_b["id"]},
        ],
    )
    data = _create_transaction(admin, templateId=template["id"])
    response = admin.post(f"/api/v1/transactions/{data['id']}/post")
    assert response.status_code == 422
    assert response.get_json()["message"] == "journal_entry_not_balanced"


def test_try_post_failure_does_not_consume_sequence(admin, app):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin,
        code="2.1.01",
        name="Hutang",
        account_type="LIABILITY",
        normal_balance="CREDIT",
    )
    template = _create_template(
        admin,
        name="Tidak Balance Auto",
        lines=[
            {
                "lineOrder": 1,
                "position": "DEBIT",
                "formula": "amount",
                "accountId": account_a["id"],
            },
            {
                "lineOrder": 2,
                "position": "CREDIT",
                "formula": "amount * 0.5",
                "accountId": account_b["id"],
            },
        ],
    )
    data = _create_transaction(admin, templateId=template["id"])

    with app.app_context():
        from app.auth.models import User
        from app.transactions.services import TransactionService

        user = db.session.scalar(
            select(User).where(User.email == "admin@example.com")
        )
        posted = TransactionService().try_post(
            data["id"], actor_id=user.id, commit=True
        )
        assert posted is False
        sequences = (
            db.session.execute(select(TransactionSequence))
            .unique()
            .scalars()
            .all()
        )
        assert all(s.last_number == 0 for s in sequences)
        transaction = db.session.get(Transaction, data["id"])
        assert transaction.status == "DRAFT"
        assert transaction.transaction_number is None
        assert transaction.entries == []


def test_post_missing_account_rejected(admin):
    template = _create_template(admin, name="Tanpa Akun")
    data = _create_transaction(admin, templateId=template["id"])
    response = admin.post(f"/api/v1/transactions/{data['id']}/post")
    assert response.status_code == 400
    assert response.get_json()["message"] == "account_not_specified_for_line"


def test_post_zero_amount_line_skipped(admin):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT"
    )
    template = _create_template(
        admin,
        name="Kondisional",
        lines=[
            {"lineOrder": 1, "position": "DEBIT", "formula": "amount", "accountId": account_a["id"]},
            {"lineOrder": 2, "position": "CREDIT", "formula": "amount", "accountId": account_b["id"]},
            {
                "lineOrder": 3,
                "position": "DEBIT",
                "formula": "amount > 1000000 ? amount * 0.02 : 0",
                "accountId": account_a["id"],
            },
            {
                "lineOrder": 4,
                "position": "CREDIT",
                "formula": "amount > 1000000 ? amount * 0.02 : 0",
                "accountId": account_b["id"],
            },
        ],
    )
    data = _create_transaction(admin, templateId=template["id"], amount="100000")
    response = admin.post(f"/api/v1/transactions/{data['id']}/post")
    assert response.status_code == 200
    posted = response.get_json()
    assert len(posted["entries"]) == 2


def test_post_absorbs_rounding_residual(admin):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT"
    )
    template = _create_template(
        admin,
        name="Pembulatan",
        lines=[
            {"lineOrder": 1, "position": "DEBIT", "formula": "amount", "accountId": account_a["id"]},
            {"lineOrder": 2, "position": "CREDIT", "formula": "amount / 3", "accountId": account_b["id"]},
            {"lineOrder": 3, "position": "CREDIT", "formula": "amount / 3", "accountId": account_b["id"]},
            {"lineOrder": 4, "position": "CREDIT", "formula": "amount / 3", "accountId": account_b["id"]},
        ],
    )
    data = _create_transaction(admin, templateId=template["id"], amount="100")
    response = admin.post(f"/api/v1/transactions/{data['id']}/post")
    assert response.status_code == 200
    posted = response.get_json()
    assert posted["totalDebit"] == "100"
    assert posted["totalCredit"] == "100"
    credits = [e["creditAmount"] for e in posted["entries"] if e["creditAmount"] != "0"]
    assert sorted(credits) == ["33", "33", "34"]


def test_post_absorbs_round_up_residual(admin):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT"
    )
    template = _create_template(
        admin,
        name="Pembulatan Naik",
        lines=[
            {"lineOrder": 1, "position": "DEBIT", "formula": "amount", "accountId": account_a["id"]},
            {"lineOrder": 2, "position": "CREDIT", "formula": "amount / 3", "accountId": account_b["id"]},
            {"lineOrder": 3, "position": "CREDIT", "formula": "amount / 3", "accountId": account_b["id"]},
            {"lineOrder": 4, "position": "CREDIT", "formula": "amount / 3", "accountId": account_b["id"]},
        ],
    )
    data = _create_transaction(admin, templateId=template["id"], amount="101")
    response = admin.post(f"/api/v1/transactions/{data['id']}/post")
    assert response.status_code == 200, response.get_json()
    posted = response.get_json()
    assert posted["totalDebit"] == "101"
    assert posted["totalCredit"] == "101"


def test_create_ignores_closing_and_source_spoofing(admin):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT"
    )
    template = _create_template(
        admin,
        name="Anti Spoof",
        lines=[
            {"lineOrder": 1, "position": "DEBIT", "formula": "amount", "accountId": account_a["id"]},
            {"lineOrder": 2, "position": "CREDIT", "formula": "amount", "accountId": account_b["id"]},
        ],
    )
    data = _create_transaction(
        admin,
        templateId=template["id"],
        closingEntry=True,
        sourceDocumentType="INVOICE",
        sourceDocumentId="00000000-0000-0000-0000-000000000000",
        variables={"amount": "1"},
    )
    assert data["closingEntry"] is False
    assert data.get("sourceDocumentType") is None
    assert data.get("sourceDocumentId") is None
    response = admin.post(f"/api/v1/transactions/{data['id']}/post")
    assert response.status_code == 200, response.get_json()
    assert response.get_json()["amount"] == "1000000"


def test_post_sequence_increments_per_year(admin):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT"
    )
    template = _create_template(
        admin,
        name="Sequence Uji",
        lines=[
            {"lineOrder": 1, "position": "DEBIT", "formula": "amount", "accountId": account_a["id"]},
            {"lineOrder": 2, "position": "CREDIT", "formula": "amount", "accountId": account_b["id"]},
        ],
    )
    first = _create_transaction(admin, templateId=template["id"])
    posted = admin.post(f"/api/v1/transactions/{first['id']}/post").get_json()
    assert posted["transactionNumber"] == "TRX-2026-0001"

    second = _create_transaction(admin, templateId=template["id"])
    posted = admin.post(f"/api/v1/transactions/{second['id']}/post").get_json()
    assert posted["transactionNumber"] == "TRX-2026-0002"


def test_post_uses_transaction_date_year(admin):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT"
    )
    template = _create_template(
        admin,
        name="Tahun Depan",
        lines=[
            {"lineOrder": 1, "position": "DEBIT", "formula": "amount", "accountId": account_a["id"]},
            {"lineOrder": 2, "position": "CREDIT", "formula": "amount", "accountId": account_b["id"]},
        ],
    )
    data = _create_transaction(
        admin,
        templateId=template["id"],
        transactionDate="2027-01-15",
    )
    posted = admin.post(f"/api/v1/transactions/{data['id']}/post").get_json()
    assert posted["transactionNumber"] == "TRX-2027-0001"
    assert posted["entries"][0]["journalNumber"] == "JE-2027-0001-01"


# ----------------------------------------------------------------------
# Void flow
# ----------------------------------------------------------------------
def _posted_transaction(admin) -> dict:
    account_a = _create_account(admin)
    account_b = _create_account(
        admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT"
    )
    template = _create_template(
        admin,
        name="Jurnal Void",
        lines=[
            {"lineOrder": 1, "position": "DEBIT", "formula": "amount", "accountId": account_a["id"]},
            {"lineOrder": 2, "position": "CREDIT", "formula": "amount", "accountId": account_b["id"]},
        ],
    )
    data = _create_transaction(admin, templateId=template["id"])
    return admin.post(f"/api/v1/transactions/{data['id']}/post").get_json()


def test_void_creates_reversal_entries(admin):
    posted = _posted_transaction(admin)
    original = posted["entries"]
    response = admin.post(
        f"/api/v1/transactions/{posted['id']}/void",
        json={"reason": "INPUT_ERROR", "notes": "Salah input"},
    )
    assert response.status_code == 200
    voided = response.get_json()
    assert voided["status"] == "VOID"
    assert voided["voidReason"] == "INPUT_ERROR"
    assert voided["voidedAt"] is not None

    reversals = [e for e in voided["entries"] if e["isReversal"]]
    assert len(reversals) == 2
    assert reversals[0]["debitAmount"] == original[0]["creditAmount"]
    assert reversals[0]["creditAmount"] == original[0]["debitAmount"]
    assert reversals[0]["reversedEntryId"] == original[0]["id"]
    assert reversals[0]["journalNumber"].startswith("JE-2026-")


def test_void_non_posted_rejected(admin):
    template = _create_template(admin)
    data = _create_transaction(admin, templateId=template["id"])
    response = admin.post(
        f"/api/v1/transactions/{data['id']}/void",
        json={"reason": "DUPLICATE"},
    )
    assert response.status_code == 422
    assert response.get_json()["message"] == "only_posted_can_be_voided"


# ----------------------------------------------------------------------
# Preview & drafts
# ----------------------------------------------------------------------


# ----------------------------------------------------------------------
# Manual journal
# ----------------------------------------------------------------------
def _manual_payload(**overrides):
    payload = {
        "transactionDate": "2026-01-20",
        "description": "Jurnal manual uji",
        "lines": [],
    }
    payload.update(overrides)
    return payload


def test_manual_journal_requires_two_lines(admin):
    account = _create_account(admin)
    response = admin.post(
        "/api/v1/journals/manual",
        json=_manual_payload(
            lines=[
                {"accountId": account["id"], "position": "DEBIT", "amount": "500000"},
            ]
        ),
    )
    assert response.status_code == 400
    assert response.get_json()["message"] == "journal_entry_requires_two_lines"


def test_manual_journal_must_balance(admin):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT"
    )
    response = admin.post(
        "/api/v1/journals/manual",
        json=_manual_payload(
            lines=[
                {"accountId": account_a["id"], "position": "DEBIT", "amount": "500000"},
                {"accountId": account_b["id"], "position": "CREDIT", "amount": "400000"},
            ]
        ),
    )
    assert response.status_code == 422
    assert response.get_json()["message"] == "journal_entry_not_balanced"


def test_manual_journal_quantizes_cents_lines_to_whole(admin):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT"
    )
    created = admin.post(
        "/api/v1/journals/manual",
        json=_manual_payload(
            lines=[
                {"accountId": account_a["id"], "position": "DEBIT", "amount": "100.6"},
                {"accountId": account_b["id"], "position": "CREDIT", "amount": "100.6"},
            ]
        ),
    )
    assert created.status_code == 201, created.get_json()
    body = created.get_json()
    assert body["amount"] == "101"
    assert body["totalDebit"] == "101"
    assert body["totalCredit"] == "101"
    posted = admin.post(f"/api/v1/journals/manual/{body['id']}/post")
    assert posted.status_code == 200, posted.get_json()


def test_manual_journal_rejects_quantized_imbalance(admin):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT"
    )
    response = admin.post(
        "/api/v1/journals/manual",
        json=_manual_payload(
            lines=[
                {"accountId": account_a["id"], "position": "DEBIT", "amount": "0.6"},
                {"accountId": account_a["id"], "position": "DEBIT", "amount": "0.6"},
                {"accountId": account_b["id"], "position": "CREDIT", "amount": "1.2"},
            ]
        ),
    )
    assert response.status_code == 422
    assert response.get_json()["message"] == "journal_entry_not_balanced"


def test_manual_journal_rejects_subunit_line(admin):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT"
    )
    response = admin.post(
        "/api/v1/journals/manual",
        json=_manual_payload(
            lines=[
                {"accountId": account_a["id"], "position": "DEBIT", "amount": "0.4"},
                {"accountId": account_b["id"], "position": "CREDIT", "amount": "0.4"},
            ]
        ),
    )
    assert response.status_code == 400
    assert response.get_json()["message"] == "amount_must_be_positive"


def test_manual_journal_post_twice_rejected(admin):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT"
    )
    created = admin.post(
        "/api/v1/journals/manual",
        json=_manual_payload(
            lines=[
                {"accountId": account_a["id"], "position": "DEBIT", "amount": "500000"},
                {"accountId": account_b["id"], "position": "CREDIT", "amount": "500000"},
            ]
        ),
    ).get_json()
    admin.post(f"/api/v1/journals/manual/{created['id']}/post")
    response = admin.post(f"/api/v1/journals/manual/{created['id']}/post")
    assert response.status_code == 422
    assert response.get_json()["message"] == "only_draft_can_be_posted"


def test_manual_journal_via_transaction_post_rejected(admin):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT"
    )
    created = admin.post(
        "/api/v1/journals/manual",
        json=_manual_payload(
            lines=[
                {"accountId": account_a["id"], "position": "DEBIT", "amount": "500000"},
                {"accountId": account_b["id"], "position": "CREDIT", "amount": "500000"},
            ]
        ),
    ).get_json()
    response = admin.post(f"/api/v1/transactions/{created['id']}/post")
    assert response.status_code == 422
    assert response.get_json()["message"] == "transaction_requires_template"


def test_manual_journal_shares_journal_sequence(admin):
    """Manual & template memakai sequence JOURNAL yang sama → nomor unik."""
    account_a = _create_account(admin)
    account_b = _create_account(
        admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT"
    )
    template = _create_template(
        admin,
        name="Urutan Nomor",
        lines=[
            {"lineOrder": 1, "position": "DEBIT", "formula": "amount", "accountId": account_a["id"]},
            {"lineOrder": 2, "position": "CREDIT", "formula": "amount", "accountId": account_b["id"]},
        ],
    )
    first = _create_transaction(admin, templateId=template["id"])
    admin.post(f"/api/v1/transactions/{first['id']}/post")

    manual = admin.post(
        "/api/v1/journals/manual",
        json=_manual_payload(
            lines=[
                {"accountId": account_a["id"], "position": "DEBIT", "amount": "100000"},
                {"accountId": account_b["id"], "position": "CREDIT", "amount": "100000"},
            ]
        ),
    ).get_json()
    admin.post(f"/api/v1/journals/manual/{manual['id']}/post")
    manual_after = admin.get(f"/api/v1/journals/manual/{manual['id']}").get_json()
    assert manual_after["entries"][0]["journalNumber"] == "JE-2026-0002-01"

    second = _create_transaction(admin, templateId=template["id"])
    response = admin.post(f"/api/v1/transactions/{second['id']}/post")
    assert response.status_code == 200
    assert response.get_json()["entries"][0]["journalNumber"] == "JE-2026-0003-01"


def test_post_negative_line_amount_rejected(admin):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT"
    )
    template = _create_template(
        admin,
        name="Formula Negatif",
        lines=[
            {"lineOrder": 1, "position": "DEBIT", "formula": "0 - amount", "accountId": account_a["id"]},
            {"lineOrder": 2, "position": "CREDIT", "formula": "amount", "accountId": account_b["id"]},
        ],
    )
    data = _create_transaction(admin, templateId=template["id"])
    response = admin.post(f"/api/v1/transactions/{data['id']}/post")
    assert response.status_code == 400
    assert response.get_json()["message"] == "negative_line_amount"


# ----------------------------------------------------------------------
# Journal list & GL
# ----------------------------------------------------------------------


def test_gl_running_balance_debit_normal(admin):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT"
    )
    template = _create_template(
        admin,
        name="GL Uji",
        lines=[
            {"lineOrder": 1, "position": "DEBIT", "formula": "amount", "accountId": account_a["id"]},
            {"lineOrder": 2, "position": "CREDIT", "formula": "amount", "accountId": account_b["id"]},
        ],
    )
    first = _create_transaction(
        admin,
        templateId=template["id"],
        transactionDate="2026-01-10",
        amount="100000",
    )
    admin.post(f"/api/v1/transactions/{first['id']}/post")
    second = _create_transaction(
        admin,
        templateId=template["id"],
        transactionDate="2026-02-10",
        amount="50000",
    )
    admin.post(f"/api/v1/transactions/{second['id']}/post")

    response = admin.get(
        f"/api/v1/journals/gl/{account_a['id']}",
        query_string={"from": "2026-02-01", "to": "2026-12-31"},
    )
    assert response.status_code == 200
    gl = response.get_json()
    assert gl["accountCode"] == account_a["accountCode"]
    assert gl["normalBalance"] == "DEBIT"
    assert gl["openingBalance"] == "100000"
    assert gl["closingBalance"] == "150000"
    assert len(gl["entries"]) == 1
    assert gl["entries"][0]["runningBalance"] == "150000"

    full = admin.get(f"/api/v1/journals/gl/{account_a['id']}").get_json()
    assert full["openingBalance"] == "0"
    assert len(full["entries"]) == 2
    assert full["entries"][0]["runningBalance"] == "100000"
    assert full["closingBalance"] == "150000"


# ----------------------------------------------------------------------
# Template formula validation
# ----------------------------------------------------------------------
def test_template_rejects_invalid_formula(admin):
    response = admin.post(
        "/api/v1/templates",
        json=_template_payload(
            name="Formula Buruk",
            lines=[
                {"lineOrder": 1, "position": "DEBIT", "formula": "amount *"},
                {"lineOrder": 2, "position": "CREDIT", "formula": "amount"},
            ],
        ),
    )
    assert response.status_code == 400
    assert response.get_json()["message"] == "invalid_formula_syntax"


# ----------------------------------------------------------------------
# RBAC
# ----------------------------------------------------------------------


def test_member_cannot_delete_or_void(member, admin):
    account_a = _create_account(admin, code="1.1.98")
    account_b = _create_account(
        admin,
        code="2.1.98",
        name="Hutang Member 2",
        account_type="LIABILITY",
        normal_balance="CREDIT",
    )
    template = _create_template(
        admin,
        name="Template Member 2",
        lines=[
            {"lineOrder": 1, "position": "DEBIT", "formula": "amount", "accountId": account_a["id"]},
            {"lineOrder": 2, "position": "CREDIT", "formula": "amount", "accountId": account_b["id"]},
        ],
    )
    data = _create_transaction(member, templateId=template["id"])
    response = member.delete(f"/api/v1/transactions/{data['id']}")
    assert response.status_code == 403

    posted = member.post(f"/api/v1/transactions/{data['id']}/post")
    assert posted.status_code == 200
    response = member.post(
        f"/api/v1/transactions/{data['id']}/void",
        json={"reason": "DUPLICATE"},
    )
    assert response.status_code == 403


def test_void_totals_exclude_reversals(admin):
    posted = _posted_transaction(admin)
    assert posted["totalDebit"] == "1000000"
    response = admin.post(
        f"/api/v1/transactions/{posted['id']}/void",
        json={"reason": "CANCELLED"},
    )
    assert response.status_code == 200
    voided = response.get_json()
    reversals = [e for e in voided["entries"] if e["isReversal"]]
    assert len(reversals) == 2
    assert voided["totalDebit"] == "1000000"
    assert voided["totalCredit"] == "1000000"


def test_post_all_zero_formula_rejected(admin):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin, code="2.1.01", name="Hutang", account_type="LIABILITY", normal_balance="CREDIT"
    )
    template = _create_template(
        admin,
        name="Jurnal Nol",
        lines=[
            {"lineOrder": 1, "position": "DEBIT", "formula": "amount * 0", "accountId": account_a["id"]},
            {"lineOrder": 2, "position": "CREDIT", "formula": "amount * 0", "accountId": account_b["id"]},
        ],
    )
    data = _create_transaction(admin, templateId=template["id"])
    response = admin.post(f"/api/v1/transactions/{data['id']}/post")
    assert response.status_code == 400
    assert (
        response.get_json()["message"]
        == "journal_entry_requires_two_lines"
    )


def test_formula_evaluate_honors_rounding_mode():
    from decimal import ROUND_HALF_EVEN

    assert FormulaEvaluator.evaluate(
        "amount", {"amount": Decimal("2.5")}
    ) == Decimal("3")
    assert FormulaEvaluator.evaluate(
        "amount", {"amount": Decimal("2.5")}, rounding=ROUND_HALF_EVEN
    ) == Decimal("2")


def test_transaction_links_closing_period_and_source_document(admin, app):
    from datetime import date

    from app.company.models import FiscalPeriod

    posted = _posted_transaction(admin)
    with app.app_context():
        transaction = db.session.get(Transaction, posted["id"])
        transaction.source_document_type = "INVOICE"
        transaction.source_document_id = "doc-123"
        period = FiscalPeriod(
            name="FY 2026",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
            status="CLOSED",
            closing_transaction_id=transaction.id,
        )
        db.session.add(period)
        db.session.commit()
        period_id = period.id

    response = admin.get(f"/api/v1/transactions/{posted['id']}/links")
    assert response.status_code == 200, response.get_json()
    assert response.get_json()["items"] == [
        {
            "type": "FISCAL_PERIOD",
            "id": period_id,
            "label": "FY 2026",
            "status": "CLOSED",
            "startDate": "2026-01-01",
            "endDate": "2026-12-31",
        },
        {
            "type": "SOURCE_DOCUMENT",
            "id": "doc-123",
            "label": "INVOICE",
        },
    ]


def test_transaction_links_empty_not_found_and_anonymous(admin, client):
    posted = _posted_transaction(admin)
    assert (
        admin.get(f"/api/v1/transactions/{posted['id']}/links").get_json()
        == {"items": []}
    )
    assert admin.get("/api/v1/transactions/missing/links").status_code == 404
    assert client.get(f"/api/v1/transactions/{posted['id']}/links").status_code == 401


def test_transaction_exchange_rate_converts_entries_to_base(admin):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin,
        code="2.1.02",
        name="Utang Valas",
        account_type="LIABILITY",
        normal_balance="CREDIT",
    )
    template = _create_template(
        admin,
        name="Jurnal Valas",
        lines=[
            {
                "lineOrder": 1,
                "position": "DEBIT",
                "formula": "amount",
                "accountId": account_a["id"],
            },
            {
                "lineOrder": 2,
                "position": "CREDIT",
                "formula": "amount",
                "accountId": account_b["id"],
            },
        ],
    )
    response = admin.post(
        "/api/v1/transactions",
        json=_transaction_payload(
            templateId=template["id"],
            amount="100",
            currencyCode="USD",
            exchangeRate="16000",
        ),
    )
    assert response.status_code == 201, response.get_json()
    data = response.get_json()
    assert data["currencyCode"] == "USD"
    assert data["exchangeRate"] == "16000"
    assert data["amount"] == "100"
    assert data["baseAmount"] == "1600000"

    posted = admin.post(f"/api/v1/transactions/{data['id']}/post")
    assert posted.status_code == 200, posted.get_json()
    body = posted.get_json()
    assert body["totalDebit"] == "1600000"
    assert body["totalCredit"] == "1600000"
    assert {entry["debitAmount"] for entry in body["entries"]} == {
        "1600000",
        "0",
    }


def test_transaction_exchange_rate_validation(admin):
    account_a = _create_account(admin)
    account_b = _create_account(
        admin,
        code="2.1.03",
        name="Utang Dua",
        account_type="LIABILITY",
        normal_balance="CREDIT",
    )
    template = _create_template(
        admin,
        name="Jurnal Valas Validasi",
        lines=[
            {
                "lineOrder": 1,
                "position": "DEBIT",
                "formula": "amount",
                "accountId": account_a["id"],
            },
            {
                "lineOrder": 2,
                "position": "CREDIT",
                "formula": "amount",
                "accountId": account_b["id"],
            },
        ],
    )
    missing_rate = admin.post(
        "/api/v1/transactions",
        json=_transaction_payload(
            templateId=template["id"], currencyCode="USD"
        ),
    )
    assert missing_rate.status_code == 400
    assert (
        missing_rate.get_json()["message"]
        == "exchange_rate_required"
    )

    bad_currency = admin.post(
        "/api/v1/transactions",
        json=_transaction_payload(
            templateId=template["id"],
            currencyCode="XYZ",
            exchangeRate="1",
        ),
    )
    assert bad_currency.status_code == 400
    assert (
        bad_currency.get_json()["message"]
        == "currency_code_invalid_currency_code"
    )

    base_ignores_rate = admin.post(
        "/api/v1/transactions",
        json=_transaction_payload(
            templateId=template["id"],
            amount="500",
            currencyCode="IDR",
            exchangeRate="99",
        ),
    )
    assert base_ignores_rate.status_code == 201, base_ignores_rate.get_json()
    body = base_ignores_rate.get_json()
    assert body["currencyCode"] == "IDR"
    assert body["exchangeRate"] == "1"
    assert body["baseAmount"] == "500"


def test_manual_journal_exchange_rate(admin):
    account_a = _create_account(admin, code="1.1.30", name="Kas Valas")
    account_b = _create_account(
        admin,
        code="2.1.30",
        name="Utang Valas MJ",
        account_type="LIABILITY",
        normal_balance="CREDIT",
    )
    payload = {
        "transactionDate": "2026-02-10",
        "description": "Bayar utang USD",
        "currencyCode": "USD",
        "exchangeRate": "15000",
        "lines": [
            {"accountId": account_b["id"], "position": "DEBIT", "amount": "2"},
            {"accountId": account_a["id"], "position": "CREDIT", "amount": "2"},
        ],
    }
    response = admin.post("/api/v1/journals/manual", json=payload)
    assert response.status_code == 201, response.get_json()
    data = response.get_json()
    assert data["currencyCode"] == "USD"
    assert data["exchangeRate"] == "15000"
    assert data["amount"] == "2"
    assert data["baseAmount"] == "30000"

    posted = admin.post(f"/api/v1/journals/manual/{data['id']}/post")
    assert posted.status_code == 200, posted.get_json()
    body = posted.get_json()
    assert body["totalDebit"] == "30000"
    assert body["totalCredit"] == "30000"


def test_closing_entry_cannot_be_voided_directly(admin, app):
    from datetime import date

    from app.company.models import FiscalPeriod

    posted = _posted_transaction(admin)
    with app.app_context():
        period = FiscalPeriod(
            name="FY Closing Guard",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
            status="CLOSED",
            closing_transaction_id=posted["id"],
        )
        db.session.add(period)
        db.session.commit()

    response = admin.post(
        f"/api/v1/transactions/{posted['id']}/void",
        json={"reason": "OTHER"},
    )
    assert response.status_code == 422
    assert (
        response.get_json()["message"]
        == "closing_entry_cannot_be_voided"
    )


def test_foreign_currency_allows_fractional_amounts(admin):
    account_a = _create_account(admin, code="1.1.40", name="Kas Sen")
    account_b = _create_account(
        admin,
        code="2.1.40",
        name="Utang Sen",
        account_type="LIABILITY",
        normal_balance="CREDIT",
    )
    response = admin.post(
        "/api/v1/journals/manual",
        json={
            "transactionDate": "2026-02-11",
            "description": "Bayar USD sen",
            "currencyCode": "USD",
            "exchangeRate": "16000",
            "lines": [
                {
                    "accountId": account_b["id"],
                    "position": "DEBIT",
                    "amount": "100.50",
                },
                {
                    "accountId": account_a["id"],
                    "position": "CREDIT",
                    "amount": "100.50",
                },
            ],
        },
    )
    assert response.status_code == 201, response.get_json()
    data = response.get_json()
    assert data["amount"] == "100.5"
    assert data["baseAmount"] == "1608000"
    assert data["totalDebit"] == "1608000"
    assert data["totalCredit"] == "1608000"


def test_preview_applies_exchange_rate(admin):
    template = _create_template(
        admin,
        name="Preview Valas",
        lines=[
            {"lineOrder": 1, "position": "DEBIT", "formula": "amount"},
            {"lineOrder": 2, "position": "CREDIT", "formula": "amount * 0.5"},
        ],
    )
    response = admin.get(
        "/api/v1/transactions/preview",
        query_string={
            "templateId": template["id"],
            "amount": "100",
            "currencyCode": "USD",
            "exchangeRate": "16000",
        },
    )
    assert response.status_code == 200, response.get_json()
    items = response.get_json()["items"]
    assert Decimal(items[0]["amount"]) == Decimal("1600000")
    assert Decimal(items[1]["amount"]) == Decimal("800000")


def test_template_update_currency_requires_amount(admin):
    account_a = _create_account(admin, code="1.1.50", name="Kas Valas Update")
    account_b = _create_account(
        admin,
        code="2.1.50",
        name="Utang Valas Update",
        account_type="LIABILITY",
        normal_balance="CREDIT",
    )
    template = _create_template(
        admin,
        name="Update Valas",
        lines=[
            {
                "lineOrder": 1,
                "position": "DEBIT",
                "formula": "amount",
                "accountId": account_a["id"],
            },
            {
                "lineOrder": 2,
                "position": "CREDIT",
                "formula": "amount",
                "accountId": account_b["id"],
            },
        ],
    )
    created = _create_transaction(admin, templateId=template["id"])

    missing_amount = admin.patch(
        f"/api/v1/transactions/{created['id']}",
        json={"currencyCode": "USD", "exchangeRate": "16000"},
    )
    assert missing_amount.status_code == 400
    assert (
        missing_amount.get_json()["message"]
        == "amount_required_for_currency_change"
    )

    updated = admin.patch(
        f"/api/v1/transactions/{created['id']}",
        json={
            "currencyCode": "USD",
            "exchangeRate": "16000",
            "amount": "100",
        },
    )
    assert updated.status_code == 200, updated.get_json()
    body = updated.get_json()
    assert body["currencyCode"] == "USD"
    assert body["amount"] == "100"
    assert body["baseAmount"] == "1600000"


def test_transaction_links_fiscal_period_admin_only(admin, member, app):
    from datetime import date

    from app.company.models import FiscalPeriod

    posted = _posted_transaction(admin)
    with app.app_context():
        period = FiscalPeriod(
            name="FY Member Guard",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
            status="CLOSED",
            closing_transaction_id=posted["id"],
        )
        db.session.add(period)
        db.session.commit()

    admin_items = admin.get(
        f"/api/v1/transactions/{posted['id']}/links"
    ).get_json()["items"]
    member_response = member.get(
        f"/api/v1/transactions/{posted['id']}/links"
    )
    assert member_response.status_code == 200
    assert any(item["type"] == "FISCAL_PERIOD" for item in admin_items)
    assert all(
        item["type"] != "FISCAL_PERIOD"
        for item in member_response.get_json()["items"]
    )


def _fp_period(
    client, name="FY 2026", start="2026-01-01", end="2026-12-31"
) -> dict:
    response = client.post(
        "/api/v1/company/fiscal-periods",
        json={"name": name, "startDate": start, "endDate": end},
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()


def _set_fiscal_required(client, required=True):
    response = client.patch(
        "/api/v1/company",
        json={
            "companyName": "Uji Fiscal",
            "fiscalYearRequired": required,
        },
    )
    assert response.status_code == 200, response.get_json()


def _fp_accounts_and_template(client):
    debit = _create_account(
        client, code="1.1.10", name="Kas Uji", account_type="ASSET",
        normal_balance="DEBIT",
    )
    credit = _create_account(
        client, code="2.1.10", name="Utang Uji", account_type="LIABILITY",
        normal_balance="CREDIT",
    )
    template = _create_template(
        client,
        name="Template Fiscal Uji",
        lines=[
            {
                "lineOrder": 1,
                "position": "DEBIT",
                "formula": "amount",
                "accountId": debit["id"],
            },
            {
                "lineOrder": 2,
                "position": "CREDIT",
                "formula": "amount",
                "accountId": credit["id"],
            },
        ],
    )
    return debit, credit, template


def test_fiscal_year_required_blocks_transaction_and_manual(admin):
    account_a, account_b, template = _fp_accounts_and_template(admin)
    _set_fiscal_required(admin, True)

    missing_period = admin.post(
        "/api/v1/transactions",
        json=_transaction_payload(template["id"]),
    )
    assert missing_period.status_code == 422
    assert missing_period.get_json()["message"] == "fiscal_period_required"

    missing_manual = admin.post(
        "/api/v1/journals/manual",
        json=_manual_payload(
            lines=[
                {"accountId": account_a["id"], "position": "DEBIT", "amount": "1000"},
                {"accountId": account_b["id"], "position": "CREDIT", "amount": "1000"},
            ]
        ),
    )
    assert missing_manual.status_code == 422
    assert missing_manual.get_json()["message"] == "fiscal_period_required"

    period = _fp_period(admin)
    created = admin.post(
        "/api/v1/transactions",
        json=_transaction_payload(
            template["id"], fiscalPeriodId=period["id"]
        ),
    )
    assert created.status_code == 201, created.get_json()
    assert created.get_json()["fiscalPeriodId"] == period["id"]
    posted = admin.post(
        f"/api/v1/transactions/{created.get_json()['id']}/post"
    )
    assert posted.status_code == 200, posted.get_json()

    manual = admin.post(
        "/api/v1/journals/manual",
        json=_manual_payload(
            fiscalPeriodId=period["id"],
            lines=[
                {"accountId": account_a["id"], "position": "DEBIT", "amount": "1000"},
                {"accountId": account_b["id"], "position": "CREDIT", "amount": "1000"},
            ],
        ),
    )
    assert manual.status_code == 201, manual.get_json()
    assert manual.get_json()["fiscalPeriodId"] == period["id"]
    manual_posted = admin.post(
        f"/api/v1/journals/manual/{manual.get_json()['id']}/post"
    )
    assert manual_posted.status_code == 200, manual_posted.get_json()


def test_fiscal_period_date_mismatch_and_closed_period(admin):
    account_a, account_b, template = _fp_accounts_and_template(admin)
    period_2026 = _fp_period(admin, "FY 2026", "2026-01-01", "2026-12-31")
    period_2027 = _fp_period(admin, "FY 2027", "2027-01-01", "2027-12-31")

    mismatch = admin.post(
        "/api/v1/transactions",
        json=_transaction_payload(
            template["id"],
            transactionDate="2026-06-01",
            fiscalPeriodId=period_2027["id"],
        ),
    )
    assert mismatch.status_code == 400
    assert mismatch.get_json()["message"] == "fiscal_period_date_mismatch"

    valid = admin.post(
        "/api/v1/transactions",
        json=_transaction_payload(
            template["id"],
            transactionDate="2026-06-01",
            fiscalPeriodId=period_2026["id"],
        ),
    )
    assert valid.status_code == 201, valid.get_json()

    closed = admin.post(
        f"/api/v1/company/fiscal-periods/{period_2026['id']}/close"
    )
    assert closed.status_code == 200, closed.get_json()

    closed_create = admin.post(
        "/api/v1/transactions",
        json=_transaction_payload(
            template["id"],
            transactionDate="2026-06-01",
            fiscalPeriodId=period_2026["id"],
        ),
    )
    assert closed_create.status_code == 422
    assert closed_create.get_json()["message"] == "fiscal_period_closed"

    closed_post = admin.post(
        f"/api/v1/transactions/{valid.get_json()['id']}/post"
    )
    assert closed_post.status_code == 422
    assert closed_post.get_json()["message"] == "fiscal_period_closed"

    closed_manual = admin.post(
        "/api/v1/journals/manual",
        json=_manual_payload(
            transactionDate="2026-06-01",
            fiscalPeriodId=period_2026["id"],
            lines=[
                {"accountId": account_a["id"], "position": "DEBIT", "amount": "1000"},
                {"accountId": account_b["id"], "position": "CREDIT", "amount": "1000"},
            ],
        ),
    )
    assert closed_manual.status_code == 422
    assert closed_manual.get_json()["message"] == "fiscal_period_closed"

    optional_blank = admin.post(
        "/api/v1/transactions",
        json=_transaction_payload(
            template["id"], transactionDate="2026-06-01"
        ),
    )
    assert optional_blank.status_code == 201, optional_blank.get_json()
    optional_post = admin.post(
        f"/api/v1/transactions/{optional_blank.get_json()['id']}/post"
    )
    assert optional_post.status_code == 422
    assert optional_post.get_json()["message"] == "fiscal_period_closed"

    open_2027 = admin.post(
        "/api/v1/transactions",
        json=_transaction_payload(
            template["id"],
            transactionDate="2027-03-01",
            fiscalPeriodId=period_2027["id"],
        ),
    )
    assert open_2027.status_code == 201, open_2027.get_json()
    assert open_2027.get_json()["fiscalPeriodId"] == period_2027["id"]
    open_post = admin.post(
        f"/api/v1/transactions/{open_2027.get_json()['id']}/post"
    )
    assert open_post.status_code == 200, open_post.get_json()


def test_update_fiscal_period_mismatch_switch_clear_and_required_toggle(admin):
    account_a, account_b, template = _fp_accounts_and_template(admin)
    period_2026 = _fp_period(admin, "FY 2026", "2026-01-01", "2026-12-31")
    period_2027 = _fp_period(admin, "FY 2027", "2027-01-01", "2027-12-31")

    created = _create_transaction(
        admin,
        templateId=template["id"],
        transactionDate="2026-06-01",
        fiscalPeriodId=period_2026["id"],
    )
    mismatch = admin.patch(
        f"/api/v1/transactions/{created['id']}",
        json={"transactionDate": "2027-02-01"},
    )
    assert mismatch.status_code == 400
    assert mismatch.get_json()["message"] == "fiscal_period_date_mismatch"

    switched = admin.patch(
        f"/api/v1/transactions/{created['id']}",
        json={
            "transactionDate": "2027-02-01",
            "fiscalPeriodId": period_2027["id"],
        },
    )
    assert switched.status_code == 200, switched.get_json()
    assert switched.get_json()["fiscalPeriodId"] == period_2027["id"]

    cleared = admin.patch(
        f"/api/v1/transactions/{created['id']}",
        json={"fiscalPeriodId": None},
    )
    assert cleared.status_code == 200, cleared.get_json()
    assert cleared.get_json().get("fiscalPeriodId") is None

    legacy_draft = _create_transaction(
        admin,
        templateId=template["id"],
        transactionDate="2026-07-01",
    )
    _set_fiscal_required(admin, True)
    blocked = admin.post(f"/api/v1/transactions/{legacy_draft['id']}/post")
    assert blocked.status_code == 422
    assert blocked.get_json()["message"] == "fiscal_period_required"

    assigned = admin.patch(
        f"/api/v1/transactions/{legacy_draft['id']}",
        json={"fiscalPeriodId": period_2026["id"]},
    )
    assert assigned.status_code == 200, assigned.get_json()
    posted = admin.post(f"/api/v1/transactions/{legacy_draft['id']}/post")
    assert posted.status_code == 200, posted.get_json()

    manual = admin.post(
        "/api/v1/journals/manual",
        json=_manual_payload(
            transactionDate="2026-06-01",
            fiscalPeriodId=period_2026["id"],
            lines=[
                {"accountId": account_a["id"], "position": "DEBIT", "amount": "1000"},
                {"accountId": account_b["id"], "position": "CREDIT", "amount": "1000"},
            ],
        ),
    )
    assert manual.status_code == 201, manual.get_json()
    manual_mismatch = admin.patch(
        f"/api/v1/journals/manual/{manual.get_json()['id']}",
        json={"transactionDate": "2027-02-01"},
    )
    assert manual_mismatch.status_code == 400
    assert (
        manual_mismatch.get_json()["message"]
        == "fiscal_period_date_mismatch"
    )
    manual_switched = admin.patch(
        f"/api/v1/journals/manual/{manual.get_json()['id']}",
        json={
            "transactionDate": "2027-02-01",
            "fiscalPeriodId": period_2027["id"],
        },
    )
    assert manual_switched.status_code == 200, manual_switched.get_json()
    assert (
        manual_switched.get_json()["fiscalPeriodId"] == period_2027["id"]
    )


def test_generic_transaction_update_rejects_manual_journal(admin):
    account_a = _create_account(admin, code="1.1.61", name="Kas Manual")
    account_b = _create_account(
        admin,
        code="2.1.61",
        name="Utang Manual",
        account_type="LIABILITY",
        normal_balance="CREDIT",
    )
    created = admin.post(
        "/api/v1/journals/manual",
        json=_manual_payload(
            lines=[
                {"accountId": account_a["id"], "position": "DEBIT", "amount": "1000"},
                {"accountId": account_b["id"], "position": "CREDIT", "amount": "1000"},
            ]
        ),
    )
    assert created.status_code == 201, created.get_json()
    manual = created.get_json()

    rejected = admin.patch(
        f"/api/v1/transactions/{manual['id']}",
        json={"amount": "2000"},
    )
    assert rejected.status_code == 422
    assert (
        rejected.get_json()["message"]
        == "manual_journal_requires_manual_endpoint"
    )
    reloaded = admin.get(f"/api/v1/journals/manual/{manual['id']}").get_json()
    assert reloaded["amount"] == "1000"
    assert reloaded["totalDebit"] == "1000"


def test_transaction_detail_mapping_includes_account_fields(admin):
    debit = _create_account(admin, code="1.1.62", name="Kas Mapping")
    credit = _create_account(
        admin,
        code="2.1.62",
        name="Utang Mapping",
        account_type="LIABILITY",
        normal_balance="CREDIT",
    )
    template = _create_template(
        admin,
        name="Mapping Presenter",
        lines=[
            {
                "lineOrder": 1,
                "position": "DEBIT",
                "formula": "amount",
                "accountHint": "BANK",
            },
            {
                "lineOrder": 2,
                "position": "CREDIT",
                "formula": "amount",
                "accountId": credit["id"],
            },
        ],
    )
    created = admin.post(
        "/api/v1/transactions",
        json=_transaction_payload(
            templateId=template["id"],
            accountMappings=[
                {
                    "templateLineId": template["lines"][0]["id"],
                    "accountId": debit["id"],
                }
            ],
        ),
    )
    assert created.status_code == 201, created.get_json()
    mapping = created.get_json()["mappings"][0]
    assert mapping["accountId"] == debit["id"]
    assert mapping["accountCode"] == "1.1.62"
    assert mapping["accountName"] == "Kas Mapping"


def test_balancer_does_not_zero_reverse_line():
    entries = [
        _entry(debit="100"),
        _entry(debit="50"),
        _entry(credit="100"),
    ]
    absorb_rounding_residual(
        entries,
        ["amount", "amount - 50", "amount"],
    )
    assert entries[1].debit_amount == Decimal("50")


def test_void_keeps_history_and_reversal_in_reports(admin):
    posted = _posted_transaction(admin)
    voided = admin.post(
        f"/api/v1/transactions/{posted['id']}/void",
        json={"reason": "CANCELLED"},
    )
    assert voided.status_code == 200, voided.get_json()

    gl = admin.get(
        "/api/v1/reports/gl",
        query_string={"from_date": "2026-01-01", "to_date": "2026-01-31"},
    )
    assert gl.status_code == 200, gl.get_json()
    items = {item["accountCode"]: item for item in gl.get_json()["items"]}
    assert items["1.1.01"]["debitAmount"] == "1000000"
    assert items["1.1.01"]["creditAmount"] == "1000000"
    assert items["1.1.01"]["closingBalance"] == "0"

    trial = admin.get(
        "/api/v1/reports/trial-balance",
        query_string={"from_date": "2026-01-01", "to_date": "2026-01-31"},
    )
    assert trial.status_code == 200, trial.get_json()
    cash_row = next(
        row for row in trial.get_json()["rows"]
        if row.get("accountCode") == "1.1.01"
    )
    assert cash_row["values"] == [
        "0",
        "0",
        "1000000",
        "1000000",
        "0",
        "0",
    ]

    hidden = admin.get(
        "/api/v1/reports/general-ledger",
        query_string={
            "from_date": "2026-01-01",
            "to_date": "2026-01-31",
        },
    )
    assert hidden.get_json()["entryCount"] == 0
    shown = admin.get(
        "/api/v1/reports/general-ledger",
        query_string={
            "from_date": "2026-01-01",
            "to_date": "2026-01-31",
            "include_cancelled": "true",
        },
    )
    assert shown.get_json()["entryCount"] == 4
    assert all(
        row["isCancelled"]
        for row in shown.get_json()["rows"]
        if row["type"] == "entry"
    )


def test_update_audits_include_money_and_lines(admin, app):
    from sqlalchemy import select

    from app.infra.audit import AuditLog

    account_a, account_b, template = _fp_accounts_and_template(admin)
    created = _create_transaction(admin, templateId=template["id"])
    response = admin.patch(
        f"/api/v1/transactions/{created['id']}",
        json={
            "amount": "2000",
            "currencyCode": "USD",
            "exchangeRate": "16000",
        },
    )
    assert response.status_code == 200, response.get_json()

    manual = admin.post(
        "/api/v1/journals/manual",
        json=_manual_payload(
            lines=[
                {"accountId": account_a["id"], "position": "DEBIT", "amount": "1000"},
                {"accountId": account_b["id"], "position": "CREDIT", "amount": "1000"},
            ]
        ),
    ).get_json()
    response = admin.patch(
        f"/api/v1/journals/manual/{manual['id']}",
        json={
            "description": "Diubah",
            "lines": [
                {"accountId": account_a["id"], "position": "DEBIT", "amount": "2000"},
                {"accountId": account_b["id"], "position": "CREDIT", "amount": "2000"},
            ],
        },
    )
    assert response.status_code == 200, response.get_json()

    with app.app_context():
        transaction_log = db.session.scalar(
            select(AuditLog).where(
                AuditLog.action == "transaction_updated",
                AuditLog.resource == f"transactions/{created['id']}",
            )
        )
        journal_log = db.session.scalar(
            select(AuditLog).where(
                AuditLog.action == "journal_updated",
                AuditLog.resource == f"transactions/{manual['id']}",
            )
        )
    assert transaction_log is not None
    assert {"amount", "currency_code", "exchange_rate"} <= set(
        transaction_log.details["changed"]
    )
    assert journal_log is not None
    assert {"description", "lines"} <= set(
        journal_log.details["changed"]
    )


def test_document_services_commit_void_and_delete_drafts(admin, app):
    from app.auth.models import User
    from app.transactions.dto import TransactionCreateIn
    from app.transactions.services import (
        DocumentPostingService,
        TransactionService,
    )

    _, _, template = _fp_accounts_and_template(admin)
    with app.app_context():
        actor_id = db.session.scalar(
            select(User.id).where(User.email == "admin@example.com")
        )
        service = TransactionService()
        posted = service.create(
            TransactionCreateIn.validate(
                _transaction_payload(template["id"])
            ),
            actor_id=actor_id,
            source_document_type="INVOICE",
            source_document_id="doc-void",
        )
        service.post(posted.id, actor_id=actor_id)
        draft = service.create(
            TransactionCreateIn.validate(
                _transaction_payload(template["id"])
            ),
            actor_id=actor_id,
            source_document_type="INVOICE",
            source_document_id="doc-draft",
        )
        posted_id = posted.id
        draft_id = draft.id
        bridge = DocumentPostingService()
        assert bridge.void_for_document(
            source_type="INVOICE",
            source_id="doc-void",
            actor_id=actor_id,
        ) == 1
        assert bridge.delete_drafts_for_document(
            source_type="INVOICE",
            source_id="doc-draft",
            actor_id=actor_id,
        ) == 1

    assert (
        admin.get(f"/api/v1/transactions/{posted_id}")
        .get_json()["status"]
        == "VOID"
    )
    assert admin.get(f"/api/v1/transactions/{draft_id}").status_code == 404
