"""Company domain models — CompanyConfig (single row) with bridge accounts."""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from framework.extensions import db
from framework.infra.uuid7 import uuid7


def _uuid() -> str:
    return uuid7()


class CompanyConfig(db.Model):
    __tablename__ = "company_config"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    # Kunci singleton: unik, jadi dua PATCH pertama yang konkuren
    # tidak bisa menghasilkan dua baris (yang membuat find_singleton
    # gagal permanen).
    singleton_key: Mapped[str] = mapped_column(
        String(36), nullable=False, default="singleton", unique=True
    )
    company_name: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    phone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    nitku: Mapped[str | None] = mapped_column(String(100), nullable=True)
    fiscal_year_start_month: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    fiscal_year_required: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="0"
    )
    currency_code: Mapped[str] = mapped_column(String(10), nullable=False, default="IDR")
    money_fraction_digits: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    rounding_mode: Mapped[str] = mapped_column(String(20), nullable=False, default="HALF_UP")
    date_format: Mapped[str] = mapped_column(
        String(20), nullable=False, default="dd-mm-yyyy", server_default="dd-mm-yyyy"
    )
    industry: Mapped[str | None] = mapped_column(String(100), nullable=True)
    receivable_account_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("chart_of_accounts.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    payable_account_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("chart_of_accounts.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    output_tax_account_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("chart_of_accounts.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    input_tax_account_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("chart_of_accounts.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    default_inventory_account_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("chart_of_accounts.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    default_cogs_account_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("chart_of_accounts.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    default_sales_account_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("chart_of_accounts.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    default_cash_account_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("chart_of_accounts.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    retained_earnings_account_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("chart_of_accounts.id", ondelete="SET NULL"),
        nullable=True, index=True,
    )
    created_on: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    changed_on: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(),
        onupdate=func.now(),
    )

    BRIDGE_FIELDS = (
        "receivable_account_id",
        "payable_account_id",
        "output_tax_account_id",
        "input_tax_account_id",
        "default_inventory_account_id",
        "default_cogs_account_id",
        "default_sales_account_id",
        "default_cash_account_id",
        "retained_earnings_account_id",
    )

class FiscalPeriod(db.Model):
    """Accounting period; CLOSED blocks posting into its date range."""

    __tablename__ = "fiscal_periods"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=_uuid
    )
    name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )
    start_date: Mapped[date] = mapped_column(
        Date, nullable=False, index=True
    )
    end_date: Mapped[date] = mapped_column(
        Date, nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="OPEN", index=True
    )
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    closed_by: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    closing_transaction_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("transactions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    created_on: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    changed_on: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('OPEN', 'CLOSED')",
            name="ck_fiscal_periods_status",
        ),
    )


__all__ = ["CompanyConfig", "FiscalPeriod"]
