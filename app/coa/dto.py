"""COA domain — input DTOs."""
from __future__ import annotations

import re

from pydantic import field_validator, model_validator

from framework.base.dto import DTOBase

ACCOUNT_TYPES = ("ASSET", "LIABILITY", "EQUITY", "REVENUE", "EXPENSE")
NORMAL_BALANCES = ("DEBIT", "CREDIT")
ACCOUNT_CODE_PATTERN = re.compile(r"^\d+(\.\d+)*$")


class AccountCreateIn(DTOBase):
    model_config = dict(DTOBase.model_config, extra="ignore")

    account_code: str = DTOBase.field(
        ..., alias="accountCode", min_length=1, max_length=20
    )
    name: str = DTOBase.field(..., min_length=1, max_length=255)
    account_type: str = DTOBase.field(
        ..., alias="accountType", min_length=1, max_length=20
    )
    normal_balance: str = DTOBase.field(
        ..., alias="normalBalance", min_length=1, max_length=10
    )
    parent_id: str | None = DTOBase.field(default=None, alias="parentId")
    is_header: bool = DTOBase.field(default=False, alias="isHeader")
    is_permanent: bool = DTOBase.field(default=False, alias="isPermanent")
    active: bool = DTOBase.field(default=True)

    @field_validator("account_code")
    @classmethod
    def validate_code(cls, v: str) -> str:
        v = v.strip()
        if not ACCOUNT_CODE_PATTERN.match(v):
            raise ValueError("invalid_account_code")
        return v

    @field_validator("account_type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        if v.strip().upper() not in ACCOUNT_TYPES:
            raise ValueError("invalid_account_type")
        return v.strip().upper()

    @field_validator("normal_balance")
    @classmethod
    def validate_balance(cls, v: str) -> str:
        if v.strip().upper() not in NORMAL_BALANCES:
            raise ValueError("invalid_normal_balance")
        return v.strip().upper()


class AccountUpdateIn(DTOBase):
    model_config = dict(DTOBase.model_config, extra="ignore")

    account_code: str | None = DTOBase.field(
        default=None, alias="accountCode", min_length=1, max_length=20
    )
    name: str | None = DTOBase.field(default=None, min_length=1, max_length=255)
    account_type: str | None = DTOBase.field(
        default=None, alias="accountType", min_length=1, max_length=20
    )
    normal_balance: str | None = DTOBase.field(
        default=None, alias="normalBalance", min_length=1, max_length=10
    )
    parent_id: str | None = DTOBase.field(default=None, alias="parentId")
    is_header: bool | None = DTOBase.field(default=None, alias="isHeader")
    is_permanent: bool | None = DTOBase.field(default=None, alias="isPermanent")
    active: bool | None = DTOBase.field(default=None)

    @field_validator("account_code")
    @classmethod
    def validate_code(cls, v: str | None) -> str | None:
        if v is None:
            return v
        v = v.strip()
        if not ACCOUNT_CODE_PATTERN.match(v):
            raise ValueError("invalid_account_code")
        return v

    @field_validator("account_type")
    @classmethod
    def validate_type(cls, v: str | None) -> str | None:
        if v is None:
            return v
        if v.strip().upper() not in ACCOUNT_TYPES:
            raise ValueError("invalid_account_type")
        return v.strip().upper()

    @field_validator("normal_balance")
    @classmethod
    def validate_balance(cls, v: str | None) -> str | None:
        if v is None:
            return v
        if v.strip().upper() not in NORMAL_BALANCES:
            raise ValueError("invalid_normal_balance")
        return v.strip().upper()

    @model_validator(mode="after")
    def check_not_empty(self):
        if not self.model_fields_set:
            raise ValueError("no_fields_to_update")
        return self
