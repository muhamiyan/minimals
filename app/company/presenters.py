"""Company domain — output presenters."""
from __future__ import annotations

from framework.base.presenter import PresenterBase


class CompanyOut(PresenterBase):
    id: str | None = PresenterBase.field(default=None)
    company_name: str = PresenterBase.field(default="", alias="companyName")
    address: str | None = PresenterBase.field(default=None)
    phone: str | None = PresenterBase.field(default=None)
    email: str | None = PresenterBase.field(default=None)
    nitku: str | None = PresenterBase.field(default=None)
    fiscal_year_start_month: int = PresenterBase.field(
        default=1, alias="fiscalYearStartMonth"
    )
    fiscal_year_required: bool = PresenterBase.field(
        default=False, alias="fiscalYearRequired"
    )
    currency_code: str = PresenterBase.field(default="IDR", alias="currencyCode")
    money_fraction_digits: int = PresenterBase.field(
        default=2, alias="moneyFractionDigits"
    )
    rounding_mode: str = PresenterBase.field(default="HALF_UP", alias="roundingMode")
    date_format: str = PresenterBase.field(
        default="dd-mm-yyyy", alias="dateFormat"
    )
    industry: str | None = PresenterBase.field(default=None)
    receivable_account_id: str | None = PresenterBase.field(
        default=None, alias="receivableAccountId"
    )
    payable_account_id: str | None = PresenterBase.field(
        default=None, alias="payableAccountId"
    )
    output_tax_account_id: str | None = PresenterBase.field(
        default=None, alias="outputTaxAccountId"
    )
    input_tax_account_id: str | None = PresenterBase.field(
        default=None, alias="inputTaxAccountId"
    )
    default_inventory_account_id: str | None = PresenterBase.field(
        default=None, alias="defaultInventoryAccountId"
    )
    default_cogs_account_id: str | None = PresenterBase.field(
        default=None, alias="defaultCogsAccountId"
    )
    default_sales_account_id: str | None = PresenterBase.field(
        default=None, alias="defaultSalesAccountId"
    )
    default_cash_account_id: str | None = PresenterBase.field(
        default=None, alias="defaultCashAccountId"
    )
    retained_earnings_account_id: str | None = PresenterBase.field(
        default=None, alias="retainedEarningsAccountId"
    )
    created_on: str | None = PresenterBase.field(default=None, alias="createdOn")
    changed_on: str | None = PresenterBase.field(default=None, alias="changedOn")

    @classmethod
    def from_config(cls, config) -> CompanyOut:
        return cls.from_model(config)


class CompanyPrintProfileOut(PresenterBase):
    company_name: str = PresenterBase.field(default="", alias="companyName")
    address: str | None = PresenterBase.field(default=None)
    phone: str | None = PresenterBase.field(default=None)
    email: str | None = PresenterBase.field(default=None)

    @classmethod
    def from_config(cls, config) -> CompanyPrintProfileOut:
        return cls.from_model(config)


class FiscalPeriodOut(PresenterBase):
    id: str
    name: str
    start_date: str = PresenterBase.field(alias="startDate")
    end_date: str = PresenterBase.field(alias="endDate")
    status: str
    closed_at: str | None = PresenterBase.field(
        default=None, alias="closedAt"
    )
    closed_by: str | None = PresenterBase.field(
        default=None, alias="closedBy"
    )
    closing_transaction_id: str | None = PresenterBase.field(
        default=None, alias="closingTransactionId"
    )
    created_on: str | None = PresenterBase.field(
        default=None, alias="createdOn"
    )

    @classmethod
    def from_period(cls, period) -> FiscalPeriodOut:
        return cls.from_model(period)


class FiscalPeriodOptionOut(PresenterBase):
    id: str
    name: str
    start_date: str = PresenterBase.field(alias="startDate")
    end_date: str = PresenterBase.field(alias="endDate")
    status: str

    @classmethod
    def from_period(cls, period) -> FiscalPeriodOptionOut:
        return cls.from_model(period)


__all__ = [
    "CompanyOut",
    "CompanyPrintProfileOut",
    "FiscalPeriodOptionOut",
    "FiscalPeriodOut",
]
