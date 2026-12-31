"""Templates domain — output presenters."""
from __future__ import annotations

from typing import Any

from framework.base.presenter import PresenterBase


class TemplateLineOut(PresenterBase):
    id: str
    line_order: int = PresenterBase.field(alias="lineOrder")
    position: str
    formula: str = PresenterBase.field(default="amount")
    description: str | None = PresenterBase.field(default=None)
    account_id: str | None = PresenterBase.field(default=None, alias="accountId")
    account_hint: str | None = PresenterBase.field(default=None, alias="accountHint")
    created_on: str | None = PresenterBase.field(default=None, alias="createdOn")


class TemplateTagOut(PresenterBase):
    id: str
    tag: str


class TemplateOut(PresenterBase):
    id: str
    name: str
    category: str
    cash_flow_category: str | None = PresenterBase.field(
        default=None, alias="cashFlowCategory"
    )
    template_type: str = PresenterBase.field(default="SIMPLE", alias="templateType")
    description: str | None = PresenterBase.field(default=None)
    is_system: bool = PresenterBase.field(default=False, alias="isSystem")
    active: bool = PresenterBase.field(default=True)
    version: int = PresenterBase.field(default=1)
    usage_count: int = PresenterBase.field(default=0, alias="usageCount")
    last_used_at: str | None = PresenterBase.field(default=None, alias="lastUsedAt")
    semantic_description: str | None = PresenterBase.field(
        default=None, alias="semanticDescription"
    )
    keywords: list[str] = PresenterBase.field(default_factory=list)
    example_merchants: list[str] = PresenterBase.field(default_factory=list, alias="exampleMerchants")
    typical_amount_min: str | None = PresenterBase.field(default=None, alias="typicalAmountMin")
    typical_amount_max: str | None = PresenterBase.field(default=None, alias="typicalAmountMax")
    merchant_patterns: list[str] = PresenterBase.field(default_factory=list, alias="merchantPatterns")
    created_on: str | None = PresenterBase.field(default=None, alias="createdOn")
    changed_on: str | None = PresenterBase.field(default=None, alias="changedOn")
    lines: list[TemplateLineOut] = PresenterBase.field(default_factory=list)
    tags: list[TemplateTagOut] = PresenterBase.field(default_factory=list)

    @classmethod
    def from_template(cls, template: Any, *, with_lines: bool = True) -> TemplateOut:
        overrides: dict[str, Any] = {}
        if with_lines:
            overrides["lines"] = [
                TemplateLineOut.from_model(line).to_dict()
                for line in getattr(template, "lines", [])
            ]
            overrides["tags"] = [
                TemplateTagOut.from_model(tag).to_dict()
                for tag in getattr(template, "tags", [])
            ]
        return cls.from_model(template, **overrides)


class TemplateListOut(PresenterBase):
    id: str
    name: str
    category: str
    cash_flow_category: str | None = PresenterBase.field(
        default=None, alias="cashFlowCategory"
    )
    template_type: str = PresenterBase.field(default="SIMPLE", alias="templateType")
    description: str | None = PresenterBase.field(default=None)
    is_system: bool = PresenterBase.field(default=False, alias="isSystem")
    active: bool = PresenterBase.field(default=True)
    version: int = PresenterBase.field(default=1)
    usage_count: int = PresenterBase.field(default=0, alias="usageCount")
    last_used_at: str | None = PresenterBase.field(default=None, alias="lastUsedAt")
    created_on: str | None = PresenterBase.field(default=None, alias="createdOn")
    changed_on: str | None = PresenterBase.field(default=None, alias="changedOn")

    @classmethod
    def from_template(cls, template: Any) -> TemplateListOut:
        return cls.from_model(template)


class PreferenceOut(PresenterBase):
    template_id: str = PresenterBase.field(alias="templateId")
    is_favorite: bool = PresenterBase.field(default=False, alias="isFavorite")
    use_count: int = PresenterBase.field(default=0, alias="useCount")
    last_used_at: str | None = PresenterBase.field(default=None, alias="lastUsedAt")

    @classmethod
    def from_preference(cls, preference: Any) -> PreferenceOut:
        return cls.from_model(preference)


__all__ = [
    "PreferenceOut",
    "TemplateLineOut",
    "TemplateListOut",
    "TemplateOut",
    "TemplateTagOut",
]
