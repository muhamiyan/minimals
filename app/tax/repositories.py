"""Tax domain repositories — query & persistence, no commit."""
from __future__ import annotations

from datetime import date

from app.tax.models import TaxTransactionDetail
from framework.base.repository import RepositoryBase
from framework.extensions import db


class TaxDetailRepository(RepositoryBase[TaxTransactionDetail]):
    model = TaxTransactionDetail

    def delete_for_transaction(self, transaction_id: str) -> None:
        db.session.query(TaxTransactionDetail).filter(
            TaxTransactionDetail.transaction_id == transaction_id
        ).delete(synchronize_session=False)

    def list_range(
        self, from_date: date, to_date: date
    ) -> list[TaxTransactionDetail]:
        return (
            db.session.query(TaxTransactionDetail)
            .filter(
                TaxTransactionDetail.transaction_date >= from_date,
                TaxTransactionDetail.transaction_date <= to_date,
            )
            .order_by(
                TaxTransactionDetail.transaction_date,
                TaxTransactionDetail.created_on,
            )
            .all()
        )


__all__ = ["TaxDetailRepository"]
