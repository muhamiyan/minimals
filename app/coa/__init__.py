"""COA domain — re-exports bp, CoaService, model, DTOs, and presenters."""
from __future__ import annotations

from app.coa.api import bp
from app.coa.dto import AccountCreateIn, AccountUpdateIn
from app.coa.models import ChartOfAccount
from app.coa.presenters import AccountOut
from app.coa.services import CoaService

__all__ = [
    "AccountCreateIn",
    "AccountOut",
    "AccountUpdateIn",
    "ChartOfAccount",
    "CoaService",
    "bp",
]
