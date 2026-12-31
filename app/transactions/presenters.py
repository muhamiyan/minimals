"""Transactions domain — output presenters."""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from pydantic import field_validator

from framework.base.presenter import PresenterBase, money_str


class JournalEntryOut(PresenterBase):
    id: str
    journal_number: str = PresenterBase.field(alias="journalNumber")
    transaction_id: str = PresenterBase.field(alias="transactionId")
    transaction_number: str | None = PresenterBase.field(
        default=None, alias="transactionNumber"
    )
    transaction_status: str | None = PresenterBase.field(
        default=None, alias="transactionStatus"
    )
    transaction_date: str | None = PresenterBase.field(
        default=None, alias="transactionDate"
    )
    account_id: str = PresenterBase.field(alias="accountId")
    account_code: str | None = PresenterBase.field(
        default=None, alias="accountCode"
    )
    account_name: str | None = PresenterBase.field(
        default=None, alias="accountName"
    )
    debit_amount: str = PresenterBase.field(alias="debitAmount")
    credit_amount: str = PresenterBase.field(alias="creditAmount")
    is_reversal: bool = PresenterBase.field(default=False, alias="isReversal")
    reversed_entry_id: str | None = PresenterBase.field(
        default=None, alias="reversedEntryId"
    )
    created_on: str | None = PresenterBase.field(default=None, alias="createdOn")

    @classmethod
    def from_entry(cls, entry: Any) -> JournalEntryOut:
        account = getattr(entry, "account", None)
        transaction = getattr(entry, "transaction", None)
        return cls.from_model(
            entry,
            account_code=getattr(account, "account_code", None),
            account_name=getattr(account, "name", None),
            transaction_number=getattr(transaction, "transaction_number", None),
            transaction_status=getattr(transaction, "status", None),
            transaction_date=(
                transaction.transaction_date.isoformat()
                if transaction is not None and transaction.transaction_date
                else None
            ),
        )


class TransactionAccountMappingOut(PresenterBase):
    id: str
    transaction_id: str = PresenterBase.field(alias="transactionId")
    template_line_id: str = PresenterBase.field(alias="templateLineId")
    account_id: str = PresenterBase.field(alias="accountId")
    account_code: str | None = PresenterBase.field(
        default=None, alias="accountCode"
    )
    account_name: str | None = PresenterBase.field(
        default=None, alias="accountName"
    )
    created_on: str | None = PresenterBase.field(default=None, alias="createdOn")

    @classmethod
    def from_mapping(cls, mapping: Any) -> TransactionAccountMappingOut:
        account = getattr(mapping, "account", None)
        return cls.from_model(
            mapping,
            account_code=getattr(account, "account_code", None),
            account_name=getattr(account, "name", None),
        )


class TransactionVariableOut(PresenterBase):
    id: str
    transaction_id: str = PresenterBase.field(alias="transactionId")
    variable_name: str = PresenterBase.field(alias="variableName")
    variable_value: str = PresenterBase.field(alias="variableValue")
    created_on: str | None = PresenterBase.field(default=None, alias="createdOn")


class TransactionOut(PresenterBase):
    id: str
    transaction_number: str | None = PresenterBase.field(
        default=None, alias="transactionNumber"
    )
    transaction_date: str = PresenterBase.field(alias="transactionDate")
    template_id: str | None = PresenterBase.field(
        default=None, alias="templateId"
    )
    template_name: str | None = PresenterBase.field(
        default=None, alias="templateName"
    )
    project_id: str | None = PresenterBase.field(
        default=None, alias="projectId"
    )
    fiscal_period_id: str | None = PresenterBase.field(
        default=None, alias="fiscalPeriodId"
    )
    amount: str = PresenterBase.field(alias="amount")
    currency_code: str = PresenterBase.field(
        default="IDR", alias="currencyCode"
    )
    exchange_rate: str = PresenterBase.field(
        default="1", alias="exchangeRate"
    )
    base_amount: str = PresenterBase.field(
        default="0", alias="baseAmount"
    )
    description: str
    reference_number: str | None = PresenterBase.field(
        default=None, alias="referenceNumber"
    )
    notes: str | None = PresenterBase.field(default=None)
    closing_entry: bool = PresenterBase.field(
        default=False, alias="closingEntry"
    )
    status: str
    void_reason: str | None = PresenterBase.field(
        default=None, alias="voidReason"
    )
    void_notes: str | None = PresenterBase.field(default=None, alias="voidNotes")
    voided_at: str | None = PresenterBase.field(default=None, alias="voidedAt")
    voided_by: str | None = PresenterBase.field(default=None, alias="voidedBy")
    posted_at: str | None = PresenterBase.field(default=None, alias="postedAt")
    posted_by: str | None = PresenterBase.field(default=None, alias="postedBy")
    source_document_type: str | None = PresenterBase.field(
        default=None, alias="sourceDocumentType"
    )
    source_document_id: str | None = PresenterBase.field(
        default=None, alias="sourceDocumentId"
    )
    total_debit: str = PresenterBase.field(alias="totalDebit")
    total_credit: str = PresenterBase.field(alias="totalCredit")
    created_on: str | None = PresenterBase.field(default=None, alias="createdOn")
    changed_on: str | None = PresenterBase.field(default=None, alias="changedOn")

    @classmethod
    def from_transaction(
        cls, transaction: Any, *, with_totals: bool = True
    ) -> TransactionOut:
        template = getattr(transaction, "template", None)
        overrides: dict[str, Any] = {
            "template_id": getattr(
                transaction, "journal_template_id", None
            ),
            "template_name": getattr(template, "name", None),
            "closing_entry": (
                getattr(transaction, "closing_period", None) is not None
            ),
        }
        if with_totals:
            entries = [
                e
                for e in (
                    getattr(transaction, "entries", None) or []
                )
                if not e.is_reversal
            ]
            overrides["total_debit"] = money_str(
                sum((e.debit_amount for e in entries), Decimal("0"))
            )
            overrides["total_credit"] = money_str(
                sum((e.credit_amount for e in entries), Decimal("0"))
            )
        else:
            overrides["total_debit"] = "0"
            overrides["total_credit"] = "0"
        return cls.from_model(transaction, **overrides)


class TransactionDetailOut(TransactionOut):
    entries: list[JournalEntryOut] = PresenterBase.field(default_factory=list)
    mappings: list[TransactionAccountMappingOut] = PresenterBase.field(
        default_factory=list
    )
    variables: list[TransactionVariableOut] = PresenterBase.field(
        default_factory=list
    )

    @classmethod
    def from_transaction(cls, transaction: Any) -> TransactionDetailOut:
        base = TransactionOut.from_transaction(transaction)
        entries = [
            JournalEntryOut.from_entry(entry)
            for entry in (getattr(transaction, "entries", None) or [])
        ]
        mappings = [
            TransactionAccountMappingOut.from_mapping(mapping)
            for mapping in (getattr(transaction, "mappings", None) or [])
        ]
        variables = [
            TransactionVariableOut.from_model(variable)
            for variable in (getattr(transaction, "variables", None) or [])
        ]
        return cls(**base.model_dump(by_alias=False), entries=entries, mappings=mappings, variables=variables)


class TransactionLinkOut(PresenterBase):
    type: str
    id: str
    label: str
    status: str | None = None
    start_date: str | None = PresenterBase.field(
        default=None, alias="startDate"
    )
    end_date: str | None = PresenterBase.field(default=None, alias="endDate")


class DraftTransactionOut(PresenterBase):
    id: str
    transaction_id: str | None = PresenterBase.field(
        default=None, alias="transactionId"
    )
    journal_template_id: str | None = PresenterBase.field(
        default=None, alias="journalTemplateId"
    )
    transaction_date: str | None = PresenterBase.field(
        default=None, alias="transactionDate"
    )
    amount: str | None = PresenterBase.field(default=None, alias="amount")
    description: str | None = PresenterBase.field(default=None)
    reference_number: str | None = PresenterBase.field(
        default=None, alias="referenceNumber"
    )
    notes: str | None = PresenterBase.field(default=None)
    created_by: str | None = PresenterBase.field(default=None, alias="createdBy")
    created_on: str | None = PresenterBase.field(default=None, alias="createdOn")
    changed_on: str | None = PresenterBase.field(default=None, alias="changedOn")


class GLEntryOut(PresenterBase):
    journal_number: str = PresenterBase.field(alias="journalNumber")
    transaction_date: str = PresenterBase.field(alias="transactionDate")
    debit_amount: str = PresenterBase.field(alias="debitAmount")
    credit_amount: str = PresenterBase.field(alias="creditAmount")
    running_balance: str = PresenterBase.field(alias="runningBalance")

    @field_validator("transaction_date", mode="before")
    @classmethod
    def _date_to_str(cls, value: Any) -> Any:
        return value.isoformat() if isinstance(value, date) else value

    @field_validator(
        "debit_amount", "credit_amount", "running_balance", mode="before"
    )
    @classmethod
    def _money_to_str(cls, value: Any) -> Any:
        return money_str(value) if isinstance(value, Decimal) else value


class GLOut(PresenterBase):
    account_id: str = PresenterBase.field(alias="accountId")
    account_code: str = PresenterBase.field(alias="accountCode")
    account_name: str = PresenterBase.field(alias="accountName")
    normal_balance: str = PresenterBase.field(alias="normalBalance")
    opening_balance: str = PresenterBase.field(alias="openingBalance")
    closing_balance: str = PresenterBase.field(alias="closingBalance")
    entries: list[GLEntryOut] = PresenterBase.field(default_factory=list)

    @field_validator("opening_balance", "closing_balance", mode="before")
    @classmethod
    def _money_to_str(cls, value: Any) -> Any:
        return money_str(value) if isinstance(value, Decimal) else value


__all__ = [
    "DraftTransactionOut",
    "GLEntryOut",
    "GLOut",
    "JournalEntryOut",
    "TransactionAccountMappingOut",
    "TransactionDetailOut",
    "TransactionLinkOut",
    "TransactionOut",
    "TransactionVariableOut",
]
