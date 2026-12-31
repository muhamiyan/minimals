"""COA domain — output presenters."""
from __future__ import annotations

from typing import Any

from framework.base.presenter import PresenterBase


class AccountOut(PresenterBase):
    id: str
    account_code: str = PresenterBase.field(alias="accountCode")
    name: str
    account_type: str = PresenterBase.field(alias="accountType")
    normal_balance: str = PresenterBase.field(alias="normalBalance")
    parent_id: str | None = PresenterBase.field(default=None, alias="parentId")
    level: int = PresenterBase.field(default=1)
    is_header: bool = PresenterBase.field(default=False, alias="isHeader")
    is_permanent: bool = PresenterBase.field(default=False, alias="isPermanent")
    active: bool = PresenterBase.field(default=True)
    created_on: str | None = PresenterBase.field(default=None, alias="createdOn")
    changed_on: str | None = PresenterBase.field(default=None, alias="changedOn")
    children: list[AccountOut] = PresenterBase.field(default_factory=list)
    balance: str = PresenterBase.field(default="0.00")

    @classmethod
    def from_account(cls, account: Any) -> AccountOut:
        children = [cls.from_account(c) for c in getattr(account, "_children", [])]
        return cls.from_model(account, children=children)

    @classmethod
    def from_flat(cls, account: Any) -> AccountOut:
        return cls.from_model(account, children=[], balance="0.00")


__all__ = ["AccountOut"]
