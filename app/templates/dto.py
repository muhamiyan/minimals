"""Templates domain — input DTOs."""
from __future__ import annotations

from decimal import Decimal

from pydantic import field_validator, model_validator

from framework.base.dto import DTOBase

TEMPLATE_CATEGORIES = ("INCOME", "EXPENSE", "PAYMENT", "RECEIPT", "TRANSFER")
CASH_FLOW_CATEGORIES = ("OPERATING", "INVESTING", "FINANCING")
TEMPLATE_TYPES = ("SIMPLE", "DETAILED")
POSITIONS = ("DEBIT", "CREDIT")
# Kosakata tertutup: hint hanya berguna kalau ada
# document type yang memetakkannya ke akun (inventory,
# invoicing, billing, production). Hint lain akan
# selalu dilewati saat generasi draft.
ACCOUNT_HINTS = (
    "PERSEDIAAN",
    "PERSEDIAAN_BAHAN",
    "PERSEDIAAN_JADI",
    "HPP",
    "PENJUALAN",
    "PENDAPATAN",
    "PIUTANG",
    "PPN_KELUARAN",
    "PPN_MASUKAN",
    "BEBAN",
    "HUTANG",
    "BANK",
)


class TemplateLineIn(DTOBase):
    line_order: int = DTOBase.field(..., alias="lineOrder", ge=1, le=1000)
    position: str = DTOBase.field(..., min_length=1, max_length=10)
    formula: str = DTOBase.field("amount", min_length=1, max_length=255)
    description: str | None = DTOBase.field(default=None, max_length=255)
    account_id: str | None = DTOBase.field(default=None, alias="accountId")
    account_hint: str | None = DTOBase.field(
        default=None, alias="accountHint", max_length=50
    )

    @field_validator("position")
    @classmethod
    def validate_position(cls, v: str) -> str:
        if v.strip().upper() not in POSITIONS:
            raise ValueError("invalid_position")
        return v.strip().upper()

    @field_validator("account_hint")
    @classmethod
    def validate_account_hint(cls, v: str | None) -> str | None:
        if v is None:
            return v
        v = v.strip().upper()
        if not v:
            return None
        if v not in ACCOUNT_HINTS:
            raise ValueError("invalid_account_hint")
        return v


class TemplateCreateIn(DTOBase):
    model_config = dict(DTOBase.model_config, extra="ignore")

    name: str = DTOBase.field(..., min_length=1, max_length=255)
    category: str = DTOBase.field(..., min_length=1, max_length=20)
    cash_flow_category: str | None = DTOBase.field(
        default=None, max_length=20, alias="cashFlowCategory"
    )
    template_type: str = DTOBase.field(
        "SIMPLE", max_length=20, alias="templateType"
    )
    description: str | None = DTOBase.field(default=None)
    is_system: bool = DTOBase.field(
        default=False, alias="isSystem"
    )
    active: bool = DTOBase.field(default=True)
    version: int = DTOBase.field(default=1, ge=1)
    semantic_description: str | None = DTOBase.field(
        default=None, alias="semanticDescription"
    )
    keywords: list[str] = DTOBase.field(default_factory=list)
    example_merchants: list[str] = DTOBase.field(
        default_factory=list, alias="exampleMerchants"
    )
    merchant_patterns: list[str] = DTOBase.field(
        default_factory=list, alias="merchantPatterns"
    )
    typical_amount_min: Decimal | None = DTOBase.field(
        default=None, alias="typicalAmountMin", ge=0
    )
    typical_amount_max: Decimal | None = DTOBase.field(
        default=None, alias="typicalAmountMax", ge=0
    )
    lines: list[TemplateLineIn] = DTOBase.field(default_factory=list)

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        if v.strip().upper() not in TEMPLATE_CATEGORIES:
            raise ValueError("invalid_category")
        return v.strip().upper()

    @field_validator("cash_flow_category")
    @classmethod
    def validate_cash_flow(cls, v: str | None) -> str | None:
        if v is None:
            return v
        if v.strip().upper() not in CASH_FLOW_CATEGORIES:
            raise ValueError("invalid_cash_flow_category")
        return v.strip().upper()

    @field_validator("template_type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        if v.strip().upper() not in TEMPLATE_TYPES:
            raise ValueError("invalid_template_type")
        return v.strip().upper()


class TemplateUpdateIn(TemplateCreateIn):
    name: str | None = DTOBase.field(default=None, min_length=1, max_length=255)
    category: str | None = DTOBase.field(default=None, min_length=1, max_length=20)
    cash_flow_category: str | None = DTOBase.field(
        default=None, max_length=20, alias="cashFlowCategory"
    )
    template_type: str | None = DTOBase.field(
        default=None, max_length=20, alias="templateType"
    )
    version: int | None = DTOBase.field(default=None, ge=1)
    typical_amount_min: Decimal | None = DTOBase.field(
        default=None, alias="typicalAmountMin", ge=0
    )
    typical_amount_max: Decimal | None = DTOBase.field(
        default=None, alias="typicalAmountMax", ge=0
    )
    is_system: bool | None = DTOBase.field(
        default=None, alias="isSystem"
    )
    active: bool | None = DTOBase.field(default=None)

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str | None) -> str | None:
        if v is None:
            return v
        if v.strip().upper() not in TEMPLATE_CATEGORIES:
            raise ValueError("invalid_category")
        return v.strip().upper()

    @field_validator("cash_flow_category")
    @classmethod
    def validate_cash_flow(cls, v: str | None) -> str | None:
        if v is None:
            return v
        if v.strip().upper() not in CASH_FLOW_CATEGORIES:
            raise ValueError("invalid_cash_flow_category")
        return v.strip().upper()

    @field_validator("template_type")
    @classmethod
    def validate_type(cls, v: str | None) -> str | None:
        if v is None:
            return v
        if v.strip().upper() not in TEMPLATE_TYPES:
            raise ValueError("invalid_template_type")
        return v.strip().upper()

    @model_validator(mode="after")
    def check_not_empty(self):
        if not self.model_fields_set:
            raise ValueError("no_fields_to_update")
        return self


class TemplateTagIn(DTOBase):
    tag: str = DTOBase.field(..., min_length=1, max_length=64)

    @field_validator("tag")
    @classmethod
    def validate_tag(cls, v: str) -> str:
        return v.strip()


class PreferenceIn(DTOBase):
    is_favorite: bool = DTOBase.field(..., alias="isFavorite")
