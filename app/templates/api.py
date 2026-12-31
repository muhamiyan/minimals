"""Templates domain HTTP endpoints — journal template CRUD + lines, tags, preferences."""
from __future__ import annotations

from flask import request
from flask_login import current_user, login_required

from app.templates.dto import (
    PreferenceIn,
    TemplateCreateIn,
    TemplateTagIn,
    TemplateUpdateIn,
)
from app.templates.presenters import (
    PreferenceOut,
    TemplateListOut,
    TemplateOut,
)
from app.templates.services import TemplateService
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

bp = BlueprintFactory("templates", __name__, url_prefix="/api/v1/templates")


@bp.get("")
@login_required
def list_templates():
    search = request.args.get("search") or None
    category = request.args.get("category") or None
    active = request.args.get("active") or None
    page = PageIn.validate(request.args)
    items, total = TemplateService().list_templates(
        search=search,
        category=category,
        active=None if active is None else active.lower() == "true",
        page=page.page,
        per_page=page.per_page,
    )
    return paginated_response(
        paginate(
            [TemplateListOut.from_template(t).to_dict() for t in items],
            total,
            page.page,
            page.per_page,
        )
    )


@bp.get("/defaults/status")
@login_required
def defaults_status():
    if denied := require_role("admin"):
        return denied

    seed_key = request.args.get("preset") or "default-templates"
    return ok(
        TemplateService().defaults_status(seed_key=str(seed_key))
    )


@bp.post("/defaults/apply")
@login_required
def apply_defaults():
    if denied := require_role("admin"):
        return denied

    payload = request.get_json(silent=True) or {}
    seed_key = payload.get("preset") or "default-templates"
    return ok(
        TemplateService().install_defaults(
            actor_id=current_user.id,
            seed_key=str(seed_key),
        )
    )


@bp.get("/preferences")
@login_required
def list_preferences():
    preferences = TemplateService().list_preferences(current_user.id)
    return ok(
        {
            "items": [
                PreferenceOut.from_preference(p).to_dict() for p in preferences
            ]
        }
    )


@bp.post("")
@login_required
def create_template():
    if denied := require_role("admin"):
        return denied

    dto = TemplateCreateIn.validate(request.get_json(silent=True) or {})
    template = TemplateService().create(dto, actor_id=current_user.id)
    return created(TemplateOut.from_template(template).to_dict())


@bp.get("/<template_id>")
@login_required
def get_template(template_id: str):
    template = TemplateService().get_template(template_id)
    return ok(TemplateOut.from_template(template).to_dict())


@bp.patch("/<template_id>")
@login_required
def update_template(template_id: str):
    if denied := require_role("admin"):
        return denied

    dto = TemplateUpdateIn.validate(request.get_json(silent=True) or {})
    template = TemplateService().update(template_id, dto, actor_id=current_user.id)
    return ok(TemplateOut.from_template(template).to_dict())


@bp.delete("/<template_id>")
@login_required
def delete_template(template_id: str):
    if denied := require_role("admin"):
        return denied

    TemplateService().delete(template_id, actor_id=current_user.id)
    return no_content()


@bp.post("/<template_id>/usage")
@login_required
def record_usage(template_id: str):
    if denied := require_role("admin"):
        return denied

    template = TemplateService().record_usage(
        template_id, actor_id=current_user.id
    )
    return ok(TemplateListOut.from_template(template).to_dict())


@bp.put("/<template_id>/preferences")
@login_required
def set_preference(template_id: str):
    dto = PreferenceIn.validate(request.get_json(silent=True) or {})
    preference = TemplateService().set_preference(
        current_user.id, template_id, dto
    )
    return ok(PreferenceOut.from_preference(preference).to_dict())


@bp.post("/<template_id>/tags")
@login_required
def add_tag(template_id: str):
    if denied := require_role("admin"):
        return denied

    dto = TemplateTagIn.validate(request.get_json(silent=True) or {})
    tag = TemplateService().add_tag(template_id, dto, actor_id=current_user.id)
    return created({"id": tag.id, "tag": tag.tag})


@bp.delete("/<template_id>/tags/<tag>")
@login_required
def remove_tag(template_id: str, tag: str):
    if denied := require_role("admin"):
        return denied

    TemplateService().remove_tag(template_id, tag, actor_id=current_user.id)
    return no_content()
