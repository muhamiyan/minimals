"""Transactions domain HTTP endpoints.

Dua blueprint:
- ``transaction_bp`` — ``/api/v1/transactions`` (transaction engine)
- ``journal_bp`` — ``/api/v1/journals`` (jurnal POSTED, manual journal, GL)
"""
from __future__ import annotations

import json
from datetime import date

from flask import request
from flask_login import current_user, login_required

from app.transactions.dto import (
    ManualJournalCreateIn,
    ManualJournalUpdateIn,
    PreviewIn,
    TransactionCreateIn,
    TransactionUpdateIn,
    TransactionVoidIn,
)
from app.transactions.presenters import (
    JournalEntryOut,
    TransactionDetailOut,
    TransactionLinkOut,
    TransactionOut,
)
from app.transactions.services import (
    JournalEntryService,
    TransactionService,
)
from framework.api import (
    BlueprintFactory,
    PageIn,
    created,
    no_content,
    ok,
    paginate,
    paginated_response,
)
from framework.auth.helpers import require_role
from framework.exceptions import ValidationFailed

transaction_bp = BlueprintFactory(
    "transactions", __name__, url_prefix="/api/v1/transactions"
)
journal_bp = BlueprintFactory(
    "journal", __name__, url_prefix="/api/v1/journals"
)


def _service() -> TransactionService:
    return TransactionService()


def _journal_service() -> JournalEntryService:
    return JournalEntryService()


def _parse_date(raw: str | None) -> date | None:
    if raw is None:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise ValidationFailed("invalid_date") from exc


# ----------------------------------------------------------------------
# Transactions
# ----------------------------------------------------------------------
@transaction_bp.get("/preview")
@login_required
def preview_transaction():
    payload: dict = {"templateId": request.args.get("templateId")}
    if request.args.get("amount"):
        payload["amount"] = request.args.get("amount")
    if request.args.get("currencyCode"):
        payload["currencyCode"] = request.args.get("currencyCode")
    if request.args.get("exchangeRate"):
        payload["exchangeRate"] = request.args.get("exchangeRate")
    variables = request.args.get("variables")
    if variables:
        try:
            payload["variables"] = json.loads(variables)
        except json.JSONDecodeError as exc:
            raise ValidationFailed("invalid_variables") from exc
    dto = PreviewIn.validate(payload)

    results = _service().preview(dto)
    return ok(
        {
            "items": [
                {
                    "lineOrder": result["line_order"],
                    "position": result["position"],
                    "formula": result["formula"],
                    "accountId": result["account_id"],
                    "accountHint": result["account_hint"],
                    "amount": str(result["amount"]),
                }
                for result in results
            ]
        }
    )


@transaction_bp.get("")
@login_required
def list_transactions():
    search = request.args.get("search") or None
    status = request.args.get("status") or None
    category = request.args.get("category") or None
    from_date = _parse_date(request.args.get("from"))
    to_date = _parse_date(request.args.get("to"))
    page = PageIn.validate(request.args)
    items, total = _service().list_transactions(
        search=search,
        status=status,
        category=category,
        from_date=from_date,
        to_date=to_date,
        page=page.page,
        per_page=page.per_page,
    )
    return paginated_response(
        paginate(
            [TransactionOut.from_transaction(t).to_dict() for t in items],
            total,
            page.page,
            page.per_page,
        )
    )


@transaction_bp.get("/drafts")
@login_required
def list_draft_transactions():
    page = PageIn.validate(request.args)
    items, total = _service().list_drafts_from_documents(
        search=request.args.get("search") or None,
        page=page.page,
        per_page=page.per_page,
    )
    return paginated_response(
        paginate(
            [TransactionOut.from_transaction(t).to_dict() for t in items],
            total,
            page.page,
            page.per_page,
        )
    )


@transaction_bp.post("")
@login_required
def create_transaction():
    dto = TransactionCreateIn.validate(request.get_json(silent=True) or {})
    transaction = _service().create(dto, actor_id=current_user.id)
    return created(
        TransactionDetailOut.from_transaction(transaction).to_dict()
    )


@transaction_bp.get("/<transaction_id>")
@login_required
def get_transaction(transaction_id: str):
    transaction = _service().get_transaction(transaction_id)
    return ok(TransactionDetailOut.from_transaction(transaction).to_dict())


@transaction_bp.get("/<transaction_id>/links")
@login_required
def get_transaction_links(transaction_id: str):
    links = _service().get_links(
        transaction_id,
        include_fiscal_period=(
            getattr(current_user, "app_role", None) == "admin"
        ),
    )
    return ok(
        {
            "items": [
                TransactionLinkOut(
                    type=link["type"],
                    id=link["id"],
                    label=link["label"],
                    status=link.get("status"),
                    start_date=link.get("start_date"),
                    end_date=link.get("end_date"),
                ).to_dict()
                for link in links
            ]
        }
    )


@transaction_bp.patch("/<transaction_id>")
@login_required
def update_transaction(transaction_id: str):
    dto = TransactionUpdateIn.validate(request.get_json(silent=True) or {})
    transaction = _service().update(
        transaction_id, dto, actor_id=current_user.id
    )
    return ok(TransactionDetailOut.from_transaction(transaction).to_dict())


@transaction_bp.delete("/<transaction_id>")
@login_required
def delete_transaction(transaction_id: str):
    if denied := require_role("admin"):
        return denied
    _service().delete(transaction_id, actor_id=current_user.id)
    return no_content()


@transaction_bp.post("/<transaction_id>/post")
@login_required
def post_transaction(transaction_id: str):
    transaction = _service().post(
        transaction_id, actor_id=current_user.id
    )
    return ok(TransactionDetailOut.from_transaction(transaction).to_dict())


@transaction_bp.post("/<transaction_id>/void")
@login_required
def void_transaction(transaction_id: str):
    if denied := require_role("admin"):
        return denied
    dto = TransactionVoidIn.validate(request.get_json(silent=True) or {})
    transaction = _service().void(
        transaction_id, dto, actor_id=current_user.id
    )
    return ok(TransactionDetailOut.from_transaction(transaction).to_dict())


# ----------------------------------------------------------------------
# Journals (POSTED entries, manual journal, GL)
# ----------------------------------------------------------------------
@journal_bp.get("")
@login_required
def list_journals():
    search = request.args.get("search") or None
    account_id = request.args.get("accountId") or None
    page = PageIn.validate(request.args)
    items, total = _journal_service().list_posted(
        search=search,
        account_id=account_id,
        page=page.page,
        per_page=page.per_page,
    )
    return paginated_response(
        paginate(
            [JournalEntryOut.from_entry(e).to_dict() for e in items],
            total,
            page.page,
            page.per_page,
        )
    )


@journal_bp.get("/gl/<account_id>")
@login_required
def get_account_gl(account_id: str):
    from_date = _parse_date(request.args.get("from"))
    to_date = _parse_date(request.args.get("to"))
    gl = _journal_service().get_account_gl(
        account_id, from_date=from_date, to_date=to_date
    )
    return ok(gl.to_dict())


@journal_bp.post("/manual")
@login_required
def create_manual_journal():
    dto = ManualJournalCreateIn.validate(
        request.get_json(silent=True) or {}
    )
    transaction = _journal_service().create_manual(
        dto, actor_id=current_user.id
    )
    return created(
        TransactionDetailOut.from_transaction(transaction).to_dict()
    )


@journal_bp.get("/manual/<transaction_id>")
@login_required
def get_manual_journal(transaction_id: str):
    transaction = _journal_service().get_manual(transaction_id)
    return ok(TransactionDetailOut.from_transaction(transaction).to_dict())


@journal_bp.patch("/manual/<transaction_id>")
@login_required
def update_manual_journal(transaction_id: str):
    dto = ManualJournalUpdateIn.validate(
        request.get_json(silent=True) or {}
    )
    transaction = _journal_service().update_manual(
        transaction_id, dto, actor_id=current_user.id
    )
    return ok(TransactionDetailOut.from_transaction(transaction).to_dict())


@journal_bp.post("/manual/<transaction_id>/post")
@login_required
def post_manual_journal(transaction_id: str):
    transaction = _journal_service().post_manual(
        transaction_id, actor_id=current_user.id
    )
    return ok(TransactionDetailOut.from_transaction(transaction).to_dict())
