"""Tax report endpoint — PPN output/input details."""
from __future__ import annotations

from datetime import date

from flask import request
from flask_login import login_required

from app.tax.services import TaxDetailService
from framework.api import BlueprintFactory, ok
from framework.auth.helpers import require_role
from framework.exceptions import ValidationFailed

bp = BlueprintFactory(
    "tax_reports", __name__, url_prefix="/api/v1/reports"
)


def _parse_date(raw: str | None) -> date | None:
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError:
        raise ValidationFailed("date_invalid_format")


@bp.get("/tax")
@login_required
def tax_report():
    if denied := require_role("admin"):
        return denied
    today = date.today()
    from_date = _parse_date(request.args.get("from_date")) or today.replace(
        day=1
    )
    to_date = _parse_date(request.args.get("to_date")) or today
    if from_date > to_date:
        raise ValidationFailed("date_range_invalid")
    return ok(TaxDetailService().report(from_date, to_date))
