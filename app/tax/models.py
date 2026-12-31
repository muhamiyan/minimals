"""Tax domain models — posted PPN detail per transaction."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from framework.extensions import db
from framework.infra.uuid7 import uuid7

TAX_TYPES = ("PPN_OUTPUT", "PPN_INPUT")


def _uuid() -> str:
    return uuid7()


class TaxTransactionDetail(db.Model):
    __tablename__ = "tax_transaction_details"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=_uuid
    )
    transaction_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("transactions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    tax_type: Mapped[str] = mapped_column(
        String(20), nullable=False, index=True
    )
    account_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("chart_of_accounts.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    transaction_date: Mapped[date] = mapped_column(
        Date, nullable=False, index=True
    )
    base_amount: Mapped[Decimal] = mapped_column(
        Numeric(19, 2), nullable=False, default=0
    )
    tax_amount: Mapped[Decimal] = mapped_column(
        Numeric(19, 2), nullable=False, default=0
    )
    created_on: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    transaction = relationship("Transaction", lazy="joined")
    account = relationship("ChartOfAccount", lazy="joined")

    __table_args__ = (
        CheckConstraint(
            "tax_type IN ('PPN_OUTPUT', 'PPN_INPUT')",
            name="ck_tax_details_type",
        ),
    )


__all__ = ["TAX_TYPES", "TaxTransactionDetail"]
