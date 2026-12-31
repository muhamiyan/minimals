"""Transactions domain — input DTOs."""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from pydantic import field_validator, model_validator

from framework.base.dto import DTOBase

TRANSACTION_STATUS = ("DRAFT", "POSTED", "VOID")
VOID_REASONS = ("INPUT_ERROR", "DUPLICATE", "CANCELLED", "OTHER")
POSITIONS = ("DEBIT", "CREDIT")
SEQUENCE_TYPES = ("TRANSACTION", "JOURNAL", "MANUAL_JOURNAL")
CURRENCY_CODES = ("IDR", "USD", "SGD", "MYR", "EUR", "GBP", "JPY", "AUD")


def _normalize_currency(value: str | None) -> str | None:
    if value is None:
        return value
    code = value.strip().upper()
    if code not in CURRENCY_CODES:
        raise ValueError("invalid_currency_code")
    return code


class AccountMappingIn(DTOBase):
    template_line_id: str = DTOBase.field(..., alias="templateLineId")
    account_id: str = DTOBase.field(..., alias="accountId")


class TransactionCreateIn(DTOBase):
    model_config = dict(DTOBase.model_config, extra="ignore")

    template_id: str = DTOBase.field(..., alias="templateId")
    transaction_date: date = DTOBase.field(..., alias="transactionDate")
    amount: Decimal = DTOBase.field(..., alias="amount", gt=0)
    currency_code: str | None = DTOBase.field(
        default=None, alias="currencyCode", max_length=10
    )
    exchange_rate: Decimal | None = DTOBase.field(
        default=None, alias="exchangeRate", gt=0
    )
    description: str = DTOBase.field(..., min_length=1, max_length=255)
    reference_number: str | None = DTOBase.field(
        default=None, alias="referenceNumber", max_length=50
    )
    notes: str | None = DTOBase.field(default=None)
    project_id: str | None = DTOBase.field(default=None, alias="projectId")
    fiscal_period_id: str | None = DTOBase.field(
        default=None, alias="fiscalPeriodId", max_length=36
    )
    account_mappings: list[AccountMappingIn] = DTOBase.field(
        default_factory=list, alias="accountMappings"
    )
    variables: dict[str, Decimal] = DTOBase.field(default_factory=dict)

    @field_validator("currency_code")
    @classmethod
    def validate_currency(cls, v: str | None) -> str | None:
        return _normalize_currency(v)


class TransactionUpdateIn(DTOBase):
    model_config = dict(DTOBase.model_config, extra="ignore")

    transaction_date: date | None = DTOBase.field(
        default=None, alias="transactionDate"
    )
    fiscal_period_id: str | None = DTOBase.field(
        default=None, alias="fiscalPeriodId", max_length=36
    )
    amount: Decimal | None = DTOBase.field(
        default=None, alias="amount", gt=0
    )
    currency_code: str | None = DTOBase.field(
        default=None, alias="currencyCode", max_length=10
    )
    exchange_rate: Decimal | None = DTOBase.field(
        default=None, alias="exchangeRate", gt=0
    )
    description: str | None = DTOBase.field(
        default=None, min_length=1, max_length=255
    )
    reference_number: str | None = DTOBase.field(
        default=None, alias="referenceNumber", max_length=50
    )
    notes: str | None = DTOBase.field(default=None)
    account_mappings: list[AccountMappingIn] | None = DTOBase.field(
        default=None, alias="accountMappings"
    )

    @field_validator("currency_code")
    @classmethod
    def validate_currency(cls, v: str | None) -> str | None:
        return _normalize_currency(v)

    @model_validator(mode="after")
    def check_not_empty(self):
        if not self.model_fields_set:
            raise ValueError("no_fields_to_update")
        return self


class TransactionVoidIn(DTOBase):
    reason: str = DTOBase.field(..., min_length=1, max_length=50)
    notes: str | None = DTOBase.field(default=None)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, v: str) -> str:
        v = v.strip().upper()
        if v not in VOID_REASONS:
            raise ValueError("invalid_void_reason")
        return v


class ManualLineIn(DTOBase):
    account_id: str = DTOBase.field(..., alias="accountId")
    position: str = DTOBase.field(..., min_length=1, max_length=10)
    amount: Decimal = DTOBase.field(..., alias="amount", gt=0)

    @field_validator("position")
    @classmethod
    def validate_position(cls, v: str) -> str:
        v = v.strip().upper()
        if v not in POSITIONS:
            raise ValueError("invalid_position")
        return v


class ManualJournalCreateIn(DTOBase):
    model_config = dict(DTOBase.model_config, extra="ignore")

    transaction_date: date = DTOBase.field(..., alias="transactionDate")
    description: str = DTOBase.field(..., min_length=1, max_length=255)
    fiscal_period_id: str | None = DTOBase.field(
        default=None, alias="fiscalPeriodId", max_length=36
    )
    currency_code: str | None = DTOBase.field(
        default=None, alias="currencyCode", max_length=10
    )
    exchange_rate: Decimal | None = DTOBase.field(
        default=None, alias="exchangeRate", gt=0
    )
    reference_number: str | None = DTOBase.field(
        default=None, alias="referenceNumber", max_length=50
    )
    notes: str | None = DTOBase.field(default=None)
    lines: list[ManualLineIn] = DTOBase.field(..., min_length=1)

    @field_validator("currency_code")
    @classmethod
    def validate_currency(cls, v: str | None) -> str | None:
        return _normalize_currency(v)


class ManualJournalUpdateIn(ManualJournalCreateIn):
    transaction_date: date | None = DTOBase.field(
        default=None, alias="transactionDate"
    )
    fiscal_period_id: str | None = DTOBase.field(
        default=None, alias="fiscalPeriodId", max_length=36
    )
    description: str | None = DTOBase.field(
        default=None, min_length=1, max_length=255
    )
    lines: list[ManualLineIn] | None = DTOBase.field(default=None)

    @model_validator(mode="after")
    def check_not_empty(self):
        if not self.model_fields_set:
            raise ValueError("no_fields_to_update")
        return self


class PreviewIn(DTOBase):
    template_id: str = DTOBase.field(..., alias="templateId")
    amount: Decimal = DTOBase.field(..., alias="amount", gt=0)
    currency_code: str | None = DTOBase.field(
        default=None, alias="currencyCode", max_length=10
    )
    exchange_rate: Decimal | None = DTOBase.field(
        default=None, alias="exchangeRate", gt=0
    )
    variables: dict[str, Decimal] = DTOBase.field(default_factory=dict)

    @field_validator("currency_code")
    @classmethod
    def validate_currency(cls, v: str | None) -> str | None:
        return _normalize_currency(v)


__all__ = [
    "AccountMappingIn",
    "ManualJournalCreateIn",
    "ManualJournalUpdateIn",
    "ManualLineIn",
    "PreviewIn",
    "TransactionCreateIn",
    "TransactionUpdateIn",
    "TransactionVoidIn",
]
