"""Company domain HTTP endpoints — single-row company config."""
from __future__ import annotations

from flask import request
from flask_login import current_user, login_required

from app.company.dto import (
    CompanyUpdateIn,
    FiscalPeriodCreateIn,
    FiscalPeriodUpdateIn,
)
from app.company.presenters import (
    CompanyOut,
    CompanyPrintProfileOut,
    FiscalPeriodOptionOut,
    FiscalPeriodOut,
)
from app.company.services import CompanyService, FiscalPeriodService
from framework.api import (
    BlueprintFactory,
    created,
    no_content,
    ok,
)
from framework.auth.helpers import require_role

bp = BlueprintFactory("company", __name__, url_prefix="/api/v1/company")


@bp.get("")
@login_required
def get_company():
    if denied := require_role("admin"):
        return denied

    config = CompanyService().get_config()
    return ok(CompanyOut.from_config(config).to_dict())


@bp.get("/print-profile")
@login_required
def get_company_print_profile():
    config = CompanyService().get_config()
    return ok(CompanyPrintProfileOut.from_config(config).to_dict())


@bp.patch("")
@login_required
def update_company():
    if denied := require_role("admin"):
        return denied

    dto = CompanyUpdateIn.validate(request.get_json(silent=True) or {})
    config = CompanyService().update(dto, actor_id=current_user.id)
    return ok(CompanyOut.from_config(config).to_dict())


# ----------------------------------------------------------------------
# Fiscal periods
# ----------------------------------------------------------------------
def _period_service() -> FiscalPeriodService:
    return FiscalPeriodService()


@bp.get("/fiscal-settings")
@login_required
def get_fiscal_settings():
    config = CompanyService().get_config()
    items = _period_service().list_periods()
    return ok(
        {
            "fiscalYearRequired": bool(config.fiscal_year_required),
            "fiscalYearStartMonth": int(config.fiscal_year_start_month),
            "items": [
                FiscalPeriodOptionOut.from_period(period).to_dict()
                for period in items
            ],
        }
    )


@bp.get("/fiscal-periods")
@login_required
def list_fiscal_periods():
    if denied := require_role("admin"):
        return denied

    items = _period_service().list_periods()
    return ok(
        {
            "items": [
                FiscalPeriodOut.from_period(period).to_dict()
                for period in items
            ]
        }
    )


@bp.post("/fiscal-periods")
@login_required
def create_fiscal_period():
    if denied := require_role("admin"):
        return denied

    dto = FiscalPeriodCreateIn.validate(
        request.get_json(silent=True) or {}
    )
    period = _period_service().create(
        dto, actor_id=current_user.id
    )
    return created(
        FiscalPeriodOut.from_period(period).to_dict()
    )


@bp.patch("/fiscal-periods/<period_id>")
@login_required
def update_fiscal_period(period_id: str):
    if denied := require_role("admin"):
        return denied

    dto = FiscalPeriodUpdateIn.validate(
        request.get_json(silent=True) or {}
    )
    period = _period_service().update(
        period_id, dto, actor_id=current_user.id
    )
    return ok(FiscalPeriodOut.from_period(period).to_dict())


@bp.delete("/fiscal-periods/<period_id>")
@login_required
def delete_fiscal_period(period_id: str):
    if denied := require_role("admin"):
        return denied

    _period_service().delete(period_id, actor_id=current_user.id)
    return no_content()


@bp.post("/fiscal-periods/<period_id>/close")
@login_required
def close_fiscal_period(period_id: str):
    if denied := require_role("admin"):
        return denied

    period = _period_service().close(
        period_id, actor_id=current_user.id
    )
    return ok(FiscalPeriodOut.from_period(period).to_dict())


@bp.post("/fiscal-periods/<period_id>/reopen")
@login_required
def reopen_fiscal_period(period_id: str):
    if denied := require_role("admin"):
        return denied

    period = _period_service().reopen(
        period_id, actor_id=current_user.id
    )
    return ok(FiscalPeriodOut.from_period(period).to_dict())
