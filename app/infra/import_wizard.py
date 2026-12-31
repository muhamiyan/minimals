"""Import Wizard endpoints — bulk import accounts and journal templates."""
from __future__ import annotations

from flask import request
from flask_login import current_user, login_required

from app.infra.import_service import ImportService
from framework.api import BlueprintFactory, ok
from framework.auth.helpers import require_role

bp = BlueprintFactory(
    "imports", __name__, url_prefix="/api/v1/imports"
)


@bp.get("/presets/<preset_key>")
@login_required
def get_preset(preset_key: str):
    if denied := require_role("admin"):
        return denied
    return ok(ImportService().preset(preset_key))


@bp.post("/accounts")
@login_required
def import_accounts():
    if denied := require_role("admin"):
        return denied
    payload = request.get_json(silent=True) or {}
    return ok(
        ImportService().import_accounts(
            payload.get("rows"),
            actor_id=current_user.id,
        )
    )


@bp.post("/templates")
@login_required
def import_templates():
    if denied := require_role("admin"):
        return denied
    payload = request.get_json(silent=True) or {}
    return ok(
        ImportService().import_templates(
            payload.get("rows"),
            actor_id=current_user.id,
        )
    )


__all__ = ["bp"]
