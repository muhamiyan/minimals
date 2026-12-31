"""COA domain HTTP endpoints — chart of accounts CRUD + tree."""
from __future__ import annotations

from flask import request
from flask_login import current_user, login_required

from app.coa.dto import AccountCreateIn, AccountUpdateIn
from app.coa.presenters import AccountOut
from app.coa.services import CoaService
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

bp = BlueprintFactory("coa", __name__, url_prefix="/api/v1/coa")


@bp.get("/accounts")
@login_required
def list_accounts():
    search = request.args.get("search") or None
    page = PageIn.validate(request.args)
    items, total = CoaService().list_accounts(
        search=search, page=page.page, per_page=page.per_page
    )
    return paginated_response(
        paginate(
            [AccountOut.from_flat(a).to_dict() for a in items],
            total,
            page.page,
            page.per_page,
        )
    )


@bp.get("/accounts/defaults/status")
@login_required
def apply_defaults_status():
    if denied := require_role("admin"):
        return denied

    return ok(CoaService().can_apply_default())


@bp.post("/accounts/defaults/apply")
@login_required
def apply_defaults():
    if denied := require_role("admin"):
        return denied

    result = CoaService().apply_default(actor_id=current_user.id)
    return ok(result)


@bp.get("/accounts/tree")
@login_required
def tree_accounts():
    roots = CoaService().get_tree()
    return ok({"items": [AccountOut.from_account(a).to_dict() for a in roots]})


@bp.get("/accounts/next-code")
@login_required
def next_account_code():
    parent_id = request.args.get("parentId") or ""
    if not parent_id:
        raise ValidationFailed("parent_account_required")
    code = CoaService().next_child_code(parent_id)
    return ok({"accountCode": code})


@bp.post("/accounts")
@login_required
def create_account():
    if denied := require_role("admin"):
        return denied

    dto = AccountCreateIn.validate(request.get_json(silent=True) or {})
    account = CoaService().create(dto, actor_id=current_user.id)
    return created(AccountOut.from_flat(account).to_dict())


@bp.get("/accounts/<account_id>")
@login_required
def get_account(account_id: str):
    account = CoaService().get_account(account_id)
    return ok(AccountOut.from_flat(account).to_dict())


@bp.patch("/accounts/<account_id>")
@login_required
def update_account(account_id: str):
    if denied := require_role("admin"):
        return denied

    dto = AccountUpdateIn.validate(request.get_json(silent=True) or {})
    account = CoaService().update(account_id, dto, actor_id=current_user.id)
    return ok(AccountOut.from_flat(account).to_dict())


@bp.delete("/accounts/<account_id>")
@login_required
def delete_account(account_id: str):
    if denied := require_role("admin"):
        return denied

    CoaService().delete(account_id, actor_id=current_user.id)
    return no_content()
