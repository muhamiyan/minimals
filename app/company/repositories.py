"""Company domain repositories — query & persistence, tanpa commit."""
from __future__ import annotations

from datetime import date

from app.company.models import CompanyConfig, FiscalPeriod
from framework.base.repository import RepositoryBase
from framework.extensions import db


class CompanyRepository(RepositoryBase[CompanyConfig]):
    model = CompanyConfig

    def find_singleton(self) -> CompanyConfig | None:
        return self.find_one()


class FiscalPeriodRepository(RepositoryBase[FiscalPeriod]):
    model = FiscalPeriod

    def get_for_update(self, period_id: str) -> FiscalPeriod | None:
        return (
            db.session.query(FiscalPeriod)
            .filter(FiscalPeriod.id == period_id)
            .with_for_update(of=FiscalPeriod)
            .first()
        )

    def list_periods(self) -> list[FiscalPeriod]:
        return (
            db.session.query(FiscalPeriod)
            .order_by(FiscalPeriod.start_date.desc())
            .all()
        )

    def find_overlapping(
        self,
        start_date: date,
        end_date: date,
        *,
        exclude_id: str | None = None,
    ) -> FiscalPeriod | None:
        q = db.session.query(FiscalPeriod).filter(
            FiscalPeriod.start_date <= end_date,
            FiscalPeriod.end_date >= start_date,
        )
        if exclude_id is not None:
            q = q.filter(FiscalPeriod.id != exclude_id)
        return q.first()

    def find_by_closing_transaction(
        self, transaction_id: str
    ) -> FiscalPeriod | None:
        return self.find_one(closing_transaction_id=transaction_id)

    def find_covering(self, value: date) -> FiscalPeriod | None:
        return (
            db.session.query(FiscalPeriod)
            .filter(
                FiscalPeriod.start_date <= value,
                FiscalPeriod.end_date >= value,
            )
            .order_by(FiscalPeriod.start_date.desc())
            .first()
        )

    def has_transactions(
        self, start_date: date, end_date: date
    ) -> bool:
        from app.transactions.models import Transaction

        return (
            db.session.query(Transaction.id)
            .filter(
                Transaction.transaction_date >= start_date,
                Transaction.transaction_date <= end_date,
            )
            .first()
            is not None
        )


__all__ = ["CompanyRepository", "FiscalPeriodRepository"]
