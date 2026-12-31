"""Company domain — input DTOs."""
from __future__ import annotations

from datetime import date

from pydantic import field_validator, model_validator

from app.company.date_format import DATE_FORMATS
from app.company.money import ROUNDING_MODES
from framework.base.dto import DTOBase

CURRENCY_CODES = ("IDR", "USD", "SGD", "MYR", "EUR", "GBP", "JPY", "AUD")
MONTHS = tuple(range(1, 13))
BIDANG_USAHA = (
    "campus",
    "coffee-shop",
    "trading",
    "it-service",
    "online-seller",
    "lainnya",
)


class CompanyUpdateIn(DTOBase):
    model_config = dict(DTOBase.model_config, extra="ignore")

    company_name: str | None = DTOBase.field(
        default=None, alias="companyName", min_length=1, max_length=255
    )
    address: str | None = DTOBase.field(default=None)
    phone: str | None = DTOBase.field(default=None, max_length=64)
    email: str | None = DTOBase.field(default=None, max_length=255)
    nitku: str | None = DTOBase.field(default=None, max_length=100)
    fiscal_year_start_month: int | None = DTOBase.field(
        default=None, alias="fiscalYearStartMonth", ge=1, le=12
    )
    fiscal_year_required: bool | None = DTOBase.field(
        default=None, alias="fiscalYearRequired"
    )
    currency_code: str | None = DTOBase.field(
        default=None, alias="currencyCode", max_length=10
    )
    money_fraction_digits: int | None = DTOBase.field(
        default=None, alias="moneyFractionDigits", ge=0, le=2
    )
    rounding_mode: str | None = DTOBase.field(
        default=None, alias="roundingMode", max_length=20
    )
    date_format: str | None = DTOBase.field(
        default=None, alias="dateFormat", max_length=20
    )
    industry: str | None = DTOBase.field(default=None, max_length=100)
    receivable_account_id: str | None = DTOBase.field(
        default=None, alias="receivableAccountId"
    )
    payable_account_id: str | None = DTOBase.field(
        default=None, alias="payableAccountId"
    )
    output_tax_account_id: str | None = DTOBase.field(
        default=None, max_length=36, alias="outputTaxAccountId"
    )
    input_tax_account_id: str | None = DTOBase.field(
        default=None, max_length=36, alias="inputTaxAccountId"
    )
    default_inventory_account_id: str | None = DTOBase.field(
        default=None, alias="defaultInventoryAccountId"
    )
    default_cogs_account_id: str | None = DTOBase.field(
        default=None, alias="defaultCogsAccountId"
    )
    default_sales_account_id: str | None = DTOBase.field(
        default=None, alias="defaultSalesAccountId"
    )
    default_cash_account_id: str | None = DTOBase.field(
        default=None, alias="defaultCashAccountId"
    )
    retained_earnings_account_id: str | None = DTOBase.field(
        default=None, alias="retainedEarningsAccountId"
    )

    @field_validator("currency_code")
    @classmethod
    def validate_currency(cls, v: str | None) -> str | None:
        if v is None:
            return v
        if v.strip().upper() not in CURRENCY_CODES:
            raise ValueError("invalid_currency_code")
        return v.strip().upper()

    @field_validator("rounding_mode")
    @classmethod
    def validate_rounding_mode(cls, v: str | None) -> str | None:
        if v is None:
            return v
        mode = v.strip().upper()
        if mode not in ROUNDING_MODES:
            raise ValueError("invalid_rounding_mode")
        return mode

    @field_validator("date_format")
    @classmethod
    def validate_date_format(cls, v: str | None) -> str | None:
        if v is None:
            return v
        cleaned = v.strip()
        if cleaned not in DATE_FORMATS:
            raise ValueError("invalid_date_format")
        return cleaned

    @field_validator("fiscal_year_start_month")
    @classmethod
    def validate_month(cls, v: int | None) -> int | None:
        if v is None:
            return v
        if v not in MONTHS:
            raise ValueError("invalid_fiscal_year_start_month")
        return v

    @field_validator("industry")
    @classmethod
    def validate_industry(cls, v: str | None) -> str | None:
        if v is None:
            return v
        v = v.strip().lower()
        if not v:
            return None
        if v not in BIDANG_USAHA:
            raise ValueError("invalid_bidang_usaha")
        return v

    @model_validator(mode="after")
    def check_not_empty(self):
        if not self.model_fields_set:
            raise ValueError("no_fields_to_update")
        return self


class FiscalPeriodCreateIn(DTOBase):
    model_config = dict(DTOBase.model_config, extra="ignore")

    name: str = DTOBase.field(
        ..., min_length=1, max_length=100
    )
    start_date: date = DTOBase.field(..., alias="startDate")
    end_date: date = DTOBase.field(..., alias="endDate")

    @model_validator(mode="after")
    def check_range(self):
        if self.start_date > self.end_date:
            raise ValueError("date_range_invalid")
        return self


class FiscalPeriodUpdateIn(DTOBase):
    model_config = dict(DTOBase.model_config, extra="ignore")

    name: str | None = DTOBase.field(
        default=None, min_length=1, max_length=100
    )
    start_date: date | None = DTOBase.field(
        default=None, alias="startDate"
    )
    end_date: date | None = DTOBase.field(
        default=None, alias="endDate"
    )

    @model_validator(mode="after")
    def check_not_empty(self):
        if not self.model_fields_set:
            raise ValueError("no_fields_to_update")
        if (
            self.start_date is not None
            and self.end_date is not None
            and self.start_date > self.end_date
        ):
            raise ValueError("date_range_invalid")
        return self


__all__ = [
    "BIDANG_USAHA",
    "CompanyUpdateIn",
    "FiscalPeriodCreateIn",
    "FiscalPeriodUpdateIn",
]
