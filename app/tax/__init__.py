"""Tax domain — PPN detail auto-populate + report."""
from __future__ import annotations

from app.tax.api import bp
from app.tax.models import TaxTransactionDetail
from app.tax.services import TaxDetailService

__all__ = ["TaxDetailService", "TaxTransactionDetail", "bp"]
