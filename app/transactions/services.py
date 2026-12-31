"""Transactions domain services — transaction engine, manual journal, GL.

Layering: services own business logic + the transaction boundary.
Cross-domain access goes through injected repositories
(TemplateRepository, TemplateLineRepository, CoaRepository) —
never through domain services of other modules, and never through
direct session commits outside ``_commit()``.
"""
from __future__ import annotations

import hashlib
from datetime import UTC, date, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from app.coa.repositories import CoaRepository
from app.coa.validation import assert_linkable
from app.company.money import (
    get_money_config,
    quantize_currency,
    quantize_journal,
)
from app.company.repositories import (
    CompanyRepository,
    FiscalPeriodRepository,
)
from app.infra.audit import log as audit_log
from app.tax.services import TaxDetailService
from app.templates.repositories import (
    TemplateLineRepository,
    TemplateRepository,
)
from app.transactions.balancer import absorb_rounding_residual
from app.transactions.dto import (
    CURRENCY_CODES,
    AccountMappingIn,
    ManualJournalCreateIn,
    ManualJournalUpdateIn,
    PreviewIn,
    TransactionCreateIn,
    TransactionUpdateIn,
    TransactionVoidIn,
)
from app.transactions.formula import FormulaEvaluator
from app.transactions.models import (
    JournalEntry,
    Transaction,
    TransactionAccountMapping,
    TransactionSequence,
    TransactionVariable,
)
from app.transactions.presenters import (
    GLEntryOut,
    GLOut,
)
from app.transactions.repositories import (
    DraftTransactionRepository,
    JournalEntryRepository,
    TransactionAccountMappingRepository,
    TransactionRepository,
    TransactionSequenceRepository,
    TransactionVariableRepository,
)
from framework.base.service import ServiceBase
from framework.exceptions import (
    Conflict,
    InvalidOperation,
    NotFound,
    ValidationFailed,
)
from framework.extensions import db

TRANSACTION_SEQUENCE = "TRANSACTION"
JOURNAL_SEQUENCE = "JOURNAL"
MANUAL_JOURNAL_SEQUENCE = "MANUAL_JOURNAL"

DOCUMENT_SOURCE_TYPES = {
    "INVOICE",
    "BILL",
    "CASHIER_SALE",
    "PRODUCTION_ORDER",
    "INVOICE_PAYMENT",
    "BILL_PAYMENT",
    "INVENTORY_TRANSACTION",
    "BANK_STATEMENT_ITEM",
}


def _is_document_managed(transaction: Transaction) -> bool:
    source_type = (transaction.source_document_type or "").upper()
    return source_type in DOCUMENT_SOURCE_TYPES


def _now() -> datetime:
    return datetime.now(UTC)


def _sum(entries: list[JournalEntry], attr: str) -> Decimal:
    return sum((getattr(e, attr) for e in entries), Decimal("0"))


class TransactionService(ServiceBase[TransactionRepository]):
    """Template-driven transaction lifecycle: DRAFT → POSTED → VOID."""

    repository_class = TransactionRepository

    def __init__(
        self,
        repo: TransactionRepository | None = None,
        templates: TemplateRepository | None = None,
        template_lines: TemplateLineRepository | None = None,
        accounts: CoaRepository | None = None,
        sequences: TransactionSequenceRepository | None = None,
        entries: JournalEntryRepository | None = None,
        mappings: TransactionAccountMappingRepository | None = None,
        variables: TransactionVariableRepository | None = None,
        drafts: DraftTransactionRepository | None = None,
        company: CompanyRepository | None = None,
        fiscal_periods: FiscalPeriodRepository | None = None,
        tax: TaxDetailService | None = None,
    ):
        super().__init__(repo)
        self._templates = templates or TemplateRepository()
        self._template_lines = template_lines or TemplateLineRepository()
        self._accounts = accounts or CoaRepository()
        self._sequences = sequences or TransactionSequenceRepository()
        self._entries = entries or JournalEntryRepository()
        self._mappings = mappings or TransactionAccountMappingRepository()
        self._variables = variables or TransactionVariableRepository()
        self._drafts = drafts or DraftTransactionRepository()
        self._company = company or CompanyRepository()
        self._fiscal_periods = (
            fiscal_periods or FiscalPeriodRepository()
        )
        self._tax = tax or TaxDetailService()

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------
    def list_transactions(
        self,
        *,
        search: str | None = None,
        status: str | None = None,
        category: str | None = None,
        from_date=None,
        to_date=None,
        page: int = 1,
        per_page: int = 20,
    ) -> tuple[list[Transaction], int]:
        return self._repo.list_transactions(
            search=search,
            status=status,
            category=category,
            from_date=from_date,
            to_date=to_date,
            page=page,
            per_page=per_page,
        )

    def get_transaction(self, transaction_id: str) -> Transaction:
        transaction = self._repo.get(transaction_id)
        if transaction is None:
            raise NotFound("transaction_not_found")
        return transaction

    def _resolve_currency(
        self,
        currency_code: str | None,
        exchange_rate: Decimal | None,
        *,
        current_currency: str | None = None,
        current_rate: Decimal | None = None,
    ) -> tuple[str, Decimal]:
        base = get_money_config().currency_code
        code = (
            currency_code or current_currency or base
        ).strip().upper() or base
        if code not in CURRENCY_CODES:
            raise ValidationFailed("invalid_currency_code")
        if code == base:
            return code, Decimal("1")
        rate_in = exchange_rate
        if (
            rate_in is None
            and current_currency is not None
            and code == current_currency
        ):
            rate_in = current_rate
        if rate_in is None:
            raise ValidationFailed("exchange_rate_required")
        rate = Decimal(rate_in).quantize(
            Decimal("0.000001"), rounding=ROUND_HALF_UP
        )
        if rate <= 0:
            raise ValidationFailed("invalid_exchange_rate")
        return code, rate

    def resolve_currency(
        self,
        currency_code: str | None,
        exchange_rate: Decimal | None,
        *,
        current_currency: str | None = None,
        current_rate: Decimal | None = None,
    ) -> tuple[str, Decimal]:
        return self._resolve_currency(
            currency_code,
            exchange_rate,
            current_currency=current_currency,
            current_rate=current_rate,
        )

    def resolve_fiscal_period(
        self,
        value: date,
        period_id: str | None,
        *,
        allow_auto: bool = False,
    ) -> str | None:
        return self._resolve_fiscal_period(
            value, period_id, allow_auto=allow_auto
        )

    def assert_open_period(self, value: date) -> None:
        self._assert_open_period(value)

    def commit_pending(self) -> None:
        self._commit()

    def get_links(
        self,
        transaction_id: str,
        *,
        include_fiscal_period: bool = True,
    ) -> list[dict[str, Any]]:
        transaction = self.get_transaction(transaction_id)
        links: list[dict[str, Any]] = []
        period = (
            self._fiscal_periods.find_by_closing_transaction(
                transaction.id
            )
            if include_fiscal_period
            else None
        )
        if period is not None:
            links.append(
                {
                    "type": "FISCAL_PERIOD",
                    "id": period.id,
                    "label": period.name,
                    "status": period.status,
                    "start_date": period.start_date.isoformat(),
                    "end_date": period.end_date.isoformat(),
                }
            )
        if (
            transaction.source_document_type
            and transaction.source_document_id
        ):
            links.append(
                {
                    "type": "SOURCE_DOCUMENT",
                    "id": transaction.source_document_id,
                    "label": transaction.source_document_type,
                    "status": None,
                }
            )
        return links

    def list_drafts_from_documents(
        self,
        *,
        search: str | None = None,
        page: int = 1,
        per_page: int = 20,
    ) -> tuple[list[Transaction], int]:
        return self._repo.find_drafts_from_documents(
            search=search,
            page=page,
            per_page=per_page,
        )

    def get_template(self, template_id: str):
        template = self._templates.get(template_id)
        if template is None:
            raise NotFound("template_not_found")
        return template

    def preview(self, dto: PreviewIn) -> list[dict]:
        """Evaluate every template line against a draft context."""
        template = self.get_template(dto.template_id)
        if (
            dto.currency_code is not None
            or dto.exchange_rate is not None
        ):
            currency_code, exchange_rate = self._resolve_currency(
                dto.currency_code, dto.exchange_rate
            )
            amount = _quantize_tx_amount(dto.amount, currency_code)
            base_amount = quantize_journal(amount * exchange_rate)
            context: dict[str, Decimal] = {"amount": base_amount}
            for name, value in dto.variables.items():
                if name != "amount":
                    context[name] = value * exchange_rate
        else:
            context = {"amount": dto.amount}
            context.update(
                {
                    name: value
                    for name, value in dto.variables.items()
                    if name != "amount"
                }
            )
        results = []
        for line in template.lines:
            results.append(
                {
                    "line_order": line.line_order,
                    "position": line.position,
                    "formula": line.formula,
                    "account_id": line.account_id,
                    "account_hint": line.account_hint,
                    "amount": FormulaEvaluator.evaluate(
                        line.formula,
                        context,
                        rounding=get_money_config().decimal_rounding,
                    ),
                }
            )
        return results

    # ------------------------------------------------------------------
    # Create DRAFT
    # ------------------------------------------------------------------
    def create(
        self,
        dto: TransactionCreateIn,
        *,
        actor_id: str,
        commit: bool = True,
        source_document_type: str | None = None,
        source_document_id: str | None = None,
    ) -> Transaction:
        template = self._templates.get(dto.template_id)
        if template is None:
            raise NotFound("template_not_found")
        fiscal_period_id = self._resolve_fiscal_period(
            dto.transaction_date, dto.fiscal_period_id
        )

        source_document_type = (
            source_document_type.upper()
            if source_document_type
            else None
        )
        posted_source_key = None
        if (
            source_document_type
            and source_document_id
            and source_document_type
            not in (
                "INVOICE",
                "BILL",
                "CASHIER_SALE",
                "PRODUCTION_ORDER",
            )
        ):
            posted_source_key = hashlib.sha1(
                f"{source_document_type}:"
                f"{source_document_id}".encode()
            ).hexdigest()
        currency_code, exchange_rate = self._resolve_currency(
            dto.currency_code, dto.exchange_rate
        )
        amount = _quantize_tx_amount(dto.amount, currency_code)
        if amount <= 0:
            raise ValidationFailed("amount_must_be_positive")
        base_amount = quantize_journal(amount * exchange_rate)
        if base_amount <= 0:
            raise ValidationFailed("base_amount_must_be_positive")
        transaction = Transaction(
            transaction_number=None,
            transaction_date=dto.transaction_date,
            journal_template_id=template.id,
            project_id=dto.project_id,
            fiscal_period_id=fiscal_period_id,
            amount=amount,
            currency_code=currency_code,
            exchange_rate=exchange_rate,
            base_amount=base_amount,
            description=dto.description,
            reference_number=dto.reference_number,
            notes=dto.notes,
            status="DRAFT",
            source_document_type=source_document_type,
            source_document_id=source_document_id,
            posted_source_key=posted_source_key,
        )
        self._repo.add(transaction)
        self._flush()

        self._attach_mappings(transaction, dto.account_mappings)
        self._attach_variables(transaction, dto.variables)
        self._templates.record_usage(template.id)

        audit_log(
            "transaction_created",
            user_id=actor_id,
            resource=f"transactions/{transaction.id}",
            details={"template": template.name},
        )
        if commit:
            self._commit()
        return transaction

    def update(
        self,
        transaction_id: str,
        dto: TransactionUpdateIn,
        *,
        actor_id: str,
    ) -> Transaction:
        transaction = self.get_transaction(transaction_id)
        if transaction.status != "DRAFT":
            raise InvalidOperation("only_draft_can_be_edited")
        if transaction.journal_template_id is None:
            raise InvalidOperation("manual_journal_requires_manual_endpoint")
        if _is_document_managed(transaction) and (
            {
                "amount",
                "transaction_date",
                "currency_code",
                "exchange_rate",
                "fiscal_period_id",
            }
            & dto.model_fields_set
        ):
            raise InvalidOperation("document_managed_transaction")

        data = dto.model_dump(
            by_alias=False,
            exclude_unset=True,
            exclude={
                "account_mappings",
                "currency_code",
                "exchange_rate",
                "fiscal_period_id",
            },
        )
        money_changed = bool(
            {"amount", "currency_code", "exchange_rate"}
            & dto.model_fields_set
        )
        if (
            "currency_code" in dto.model_fields_set
            and dto.currency_code is not None
            and dto.currency_code != transaction.currency_code
            and "amount" not in dto.model_fields_set
        ):
            raise ValidationFailed("amount_required_for_currency_change")
        currency_code = transaction.currency_code
        exchange_rate = transaction.exchange_rate
        if money_changed:
            currency_code, exchange_rate = self._resolve_currency(
                dto.currency_code,
                dto.exchange_rate,
                current_currency=transaction.currency_code,
                current_rate=transaction.exchange_rate,
            )
        nullable = {"reference_number", "notes"}
        for key, value in data.items():
            if key == "amount" and value is not None:
                value = _quantize_tx_amount(value, currency_code)
                if value <= 0:
                    raise ValidationFailed("amount_must_be_positive")
            if value is None and key not in nullable:
                continue
            setattr(transaction, key, value)

        period_input = (
            dto.fiscal_period_id
            if "fiscal_period_id" in dto.model_fields_set
            else transaction.fiscal_period_id
        )
        transaction.fiscal_period_id = self._resolve_fiscal_period(
            transaction.transaction_date, period_input
        )

        if money_changed:
            transaction.currency_code = currency_code
            transaction.exchange_rate = exchange_rate
            transaction.base_amount = quantize_journal(
                transaction.amount * exchange_rate
            )
            if transaction.base_amount <= 0:
                raise ValidationFailed("base_amount_must_be_positive")

        if "account_mappings" in dto.model_fields_set and (
            dto.account_mappings is not None
        ):
            self._replace_mappings(transaction, dto.account_mappings)

        self._flush()
        changed = set(data.keys())
        for key in (
            "currency_code",
            "exchange_rate",
            "fiscal_period_id",
            "account_mappings",
        ):
            if key in dto.model_fields_set:
                changed.add(key)
        audit_log(
            "transaction_updated",
            user_id=actor_id,
            resource=f"transactions/{transaction.id}",
            details={"changed": sorted(changed)},
        )
        self._commit()
        return transaction

    def delete(
        self,
        transaction_id: str,
        *,
        actor_id: str,
        commit: bool = True,
    ) -> Transaction:
        transaction = self.get_transaction(transaction_id)
        if transaction.status != "DRAFT":
            raise InvalidOperation("only_draft_can_be_deleted")

        self._drafts.unlink_for_transaction(transaction_id)
        self._repo.delete(transaction)
        audit_log(
            "transaction_deleted",
            user_id=actor_id,
            resource=f"transactions/{transaction_id}",
            details={},
        )
        if commit:
            self._commit()
        return transaction

    def delete_drafts_for_document(
        self,
        *,
        source_type: str,
        source_id: str,
        actor_id: str,
        commit: bool = True,
    ) -> int:
        drafts = self._repo.find_drafts_for_document(
            source_type=source_type, source_id=source_id
        )
        for draft in drafts:
            self.delete(draft.id, actor_id=actor_id, commit=False)
        if drafts and commit:
            self._commit()
        return len(drafts)

    def find_by_document(
        self, *, source_type: str, source_id: str
    ) -> list[Transaction]:
        return self._repo.find_by_document(
            source_type=source_type, source_id=source_id
        )

    def _fiscal_year_required(self) -> bool:
        config = self._company.find_singleton()
        return bool(config and config.fiscal_year_required)

    def _resolve_fiscal_period(
        self,
        value: date,
        period_id: str | None,
        *,
        allow_auto: bool = False,
    ) -> str | None:
        required = self._fiscal_year_required()
        if period_id is None:
            if allow_auto:
                period = self._fiscal_periods.find_covering(value)
                if period is not None and period.status == "OPEN":
                    return period.id
                if required:
                    if period is not None:
                        raise InvalidOperation("fiscal_period_closed")
                    raise InvalidOperation("fiscal_period_required")
                return None
            if required:
                raise InvalidOperation("fiscal_period_required")
            return None
        period = self._fiscal_periods.get(period_id)
        if period is None:
            raise NotFound("fiscal_period_not_found")
        if value < period.start_date or value > period.end_date:
            raise ValidationFailed("fiscal_period_date_mismatch")
        if period.status == "CLOSED":
            raise InvalidOperation("fiscal_period_closed")
        return period.id

    def _assert_open_period(self, value: date) -> None:
        period = self._fiscal_periods.find_covering(value)
        if period is not None and period.status == "CLOSED":
            raise InvalidOperation("fiscal_period_closed")

    def sync_tax_details(
        self, transaction: Transaction, entries: list
    ) -> None:
        try:
            self._tax.generate_for_transaction(
                transaction, entries
            )
        except Exception as exc:
            from framework.logging import get_logger

            get_logger(__name__).exception(
                "gagal menyinkronkan detail pajak"
            )
            raise InvalidOperation("tax_detail_failed") from exc

    def find_posted_by_document(
        self, *, source_type: str, source_id: str
    ) -> list[Transaction]:
        return self._repo.find_posted_by_document(
            source_type=source_type, source_id=source_id
        )

    def _get_for_update(self, transaction_id: str) -> Transaction:
        transaction = self._repo.get_for_update(transaction_id)
        if transaction is None:
            raise NotFound("transaction_not_found")
        return transaction

    # ------------------------------------------------------------------
    # Post (DRAFT → POSTED)
    # ------------------------------------------------------------------
    def post(
        self,
        transaction_id: str,
        *,
        actor_id: str,
        commit: bool = True,
    ) -> Transaction:
        transaction = self._get_for_update(transaction_id)
        if transaction.status != "DRAFT":
            raise InvalidOperation("only_draft_can_be_posted")
        if transaction.journal_template_id is None:
            raise InvalidOperation("transaction_requires_template")

        transaction.fiscal_period_id = self._resolve_fiscal_period(
            transaction.transaction_date, transaction.fiscal_period_id
        )
        self._assert_open_period(transaction.transaction_date)

        year = transaction.transaction_date.year
        if transaction.transaction_number is None:
            number = self._next_sequence_number(
                TRANSACTION_SEQUENCE, year
            )
            transaction.transaction_number = (
                f"TRX-{year}-{number:04d}"
            )

        if transaction.entries:
            for entry in list(transaction.entries):
                self._entries.delete(entry)
            self._flush()
        self._generate_entries(transaction)

        entries = self._entries.find_by_transaction(transaction.id)
        if len(entries) < 2:
            raise ValidationFailed("journal_entry_requires_two_lines")
        total_debit = _sum(entries, "debit_amount")
        total_credit = _sum(entries, "credit_amount")
        if total_debit != total_credit:
            raise InvalidOperation("journal_entry_not_balanced")

        self.sync_tax_details(transaction, entries)
        transaction.status = "POSTED"
        transaction.posted_at = _now()
        transaction.posted_by = actor_id
        self._flush()
        audit_log(
            "transaction_posted",
            user_id=actor_id,
            resource=f"transactions/{transaction.id}",
            details={"number": transaction.transaction_number},
        )
        if commit:
            self._commit()
        return transaction

    def try_post(
        self,
        transaction_id: str,
        *,
        actor_id: str,
        commit: bool = True,
    ) -> bool:
        """Post best-effort untuk dokumen operasional (mis. kasir).

        Return ``False`` kalau voucher tidak bisa dipost — mis. kurang
        dari dua baris atau tidak seimbang — dan voucher dibiarkan DRAFT
        bersih tanpa baris jurnal parsial. Baris template tanpa akun
        dilewati saat compose; kegagalan posting hanya ditandai DRAFT.
        """
        transaction = self._repo.get(transaction_id)
        if transaction is None:
            raise NotFound("transaction_not_found")
        savepoint = db.session.begin_nested()
        try:
            self.post(transaction_id, actor_id=actor_id, commit=False)
        except (ValidationFailed, InvalidOperation) as exc:
            savepoint.rollback()
            audit_log(
                "transaction_auto_post_skipped",
                user_id=actor_id,
                resource=f"transactions/{transaction.id}",
                details={"reason": exc.message},
            )
            if commit:
                self._commit()
            return False
        savepoint.commit()
        if commit:
            self._commit()
        return True

    def _generate_entries(self, transaction: Transaction) -> None:
        template = self._templates.get(transaction.journal_template_id)
        if template is None or not template.lines:
            raise InvalidOperation("template_requires_lines")

        year = transaction.transaction_date.year
        journal_base = (
            f"JE-{year}-"
            f"{self._next_sequence_number(JOURNAL_SEQUENCE, year):04d}"
        )

        mapping_by_line = {
            mapping.template_line_id: mapping.account_id
            for mapping in transaction.mappings
        }
        rate = _base_rate(transaction)
        base_amount = transaction.base_amount or quantize_journal(
            transaction.amount * rate
        )
        context: dict[str, Decimal] = {"amount": base_amount}
        for variable in transaction.variables:
            if variable.variable_name == "amount":
                continue
            context[variable.variable_name] = (
                variable.variable_value * rate
            )

        entries: list[JournalEntry] = []
        formulas: list[str | None] = []
        skipped_for_missing = 0
        line_counter = 0
        for line in template.lines:
            account_id = mapping_by_line.get(line.id) or line.account_id
            if account_id is None:
                skipped_for_missing += 1
                continue
            amount = FormulaEvaluator.evaluate(
                line.formula,
                context,
                rounding=get_money_config().decimal_rounding,
            )
            if amount == 0:
                continue
            if amount < 0:
                raise ValidationFailed("negative_line_amount")
            assert_linkable(self._accounts.get(account_id))
            line_counter += 1
            if line.position == "DEBIT":
                entry = JournalEntry(
                    journal_number=f"{journal_base}-{line_counter:02d}",
                    account_id=account_id,
                    debit_amount=amount,
                    credit_amount=Decimal("0"),
                )
            else:
                entry = JournalEntry(
                    journal_number=f"{journal_base}-{line_counter:02d}",
                    account_id=account_id,
                    debit_amount=Decimal("0"),
                    credit_amount=amount,
                )
            entries.append(entry)
            formulas.append(line.formula)

        if not entries and skipped_for_missing:
            raise ValidationFailed("account_not_specified_for_line")
        absorb_rounding_residual(entries, formulas)
        for entry in entries:
            entry.transaction_id = transaction.id
            self._entries.add(entry)
        self._flush()

    # ------------------------------------------------------------------
    # Void (POSTED → VOID)
    # ------------------------------------------------------------------
    def void(
        self,
        transaction_id: str,
        dto: TransactionVoidIn,
        *,
        actor_id: str,
        commit: bool = True,
        check_period: bool = True,
        allow_document: bool = False,
        allow_closing: bool = False,
    ) -> Transaction:
        transaction = self._get_for_update(transaction_id)
        if transaction.status != "POSTED":
            raise InvalidOperation("only_posted_can_be_voided")
        if (
            not allow_closing
            and self._fiscal_periods.find_by_closing_transaction(
                transaction.id
            )
            is not None
        ):
            raise InvalidOperation("closing_entry_cannot_be_voided")
        if _is_document_managed(transaction) and not allow_document:
            raise InvalidOperation("document_managed_transaction")
        if check_period:
            self._assert_open_period(transaction.transaction_date)
        year = transaction.transaction_date.year
        reversal_base = (
            f"JE-{year}-"
            f"{self._next_sequence_number(JOURNAL_SEQUENCE, year):04d}"
        )

        originals = [
            entry
            for entry in transaction.entries
            if not entry.is_reversal
        ]
        for counter, original in enumerate(originals, start=1):
            reversal = JournalEntry(
                journal_number=f"{reversal_base}-{counter:02d}",
                account_id=original.account_id,
                debit_amount=original.credit_amount,
                credit_amount=original.debit_amount,
                is_reversal=True,
                reversed_entry_id=original.id,
            )
            reversal.transaction_id = transaction.id
            self._entries.add(reversal)
        self._tax.delete_for_transaction(transaction.id)

        transaction.status = "VOID"
        transaction.posted_source_key = None
        transaction.void_reason = dto.reason
        transaction.void_notes = dto.notes
        transaction.voided_at = _now()
        transaction.voided_by = actor_id
        self._flush()
        audit_log(
            "transaction_voided",
            user_id=actor_id,
            resource=f"transactions/{transaction.id}",
            details={"reason": dto.reason},
        )
        if commit:
            self._commit()
        return transaction

    # ------------------------------------------------------------------
    # Sequences & mappings
    # ------------------------------------------------------------------
    def _next_sequence_number(self, sequence_type: str, year: int) -> int:
        sequence = self._sequences.get_for_update(sequence_type, year)
        if sequence is None:
            sequence = TransactionSequence(
                sequence_type=sequence_type,
                year=year,
                last_number=0,
            )
            self._sequences.add(sequence)
            self._flush()
        sequence.last_number += 1
        self._flush()
        return sequence.last_number

    def _attach_mappings(
        self, transaction: Transaction, mappings: list[AccountMappingIn]
    ) -> None:
        template_id = transaction.journal_template_id
        for mapping_in in mappings:
            line = self._template_lines.get(mapping_in.template_line_id)
            if line is None or line.template_id != template_id:
                raise NotFound("template_line_not_found")
            account = self._accounts.get(mapping_in.account_id)
            assert_linkable(account)
            self._mappings.add(
                TransactionAccountMapping(
                    transaction_id=transaction.id,
                    template_line_id=line.id,
                    account_id=account.id,
                )
            )
        self._flush()

    def _replace_mappings(
        self, transaction: Transaction, mappings: list[AccountMappingIn]
    ) -> None:
        existing = self._mappings.find_for_transaction(transaction.id)
        for mapping in existing:
            self._mappings.delete(mapping)
        self._flush()
        self._attach_mappings(transaction, mappings)

    def _attach_variables(
        self, transaction: Transaction, variables: dict[str, Decimal]
    ) -> None:
        for name, value in variables.items():
            self._variables.add(
                TransactionVariable(
                    transaction_id=transaction.id,
                    variable_name=name,
                    variable_value=value,
                )
            )
        self._flush()


class JournalEntryService(ServiceBase[JournalEntryRepository]):
    """Manual journal (tanpa template) + daftar jurnal + GL."""

    repository_class = JournalEntryRepository

    def __init__(
        self,
        repo: JournalEntryRepository | None = None,
        transactions: TransactionRepository | None = None,
        transaction_service: TransactionService | None = None,
        accounts: CoaRepository | None = None,
        sequences: TransactionSequenceRepository | None = None,
    ):
        super().__init__(repo)
        self._transactions = transactions or TransactionRepository()
        self._transaction_service = (
            transaction_service or TransactionService()
        )
        self._accounts = accounts or CoaRepository()
        self._sequences = sequences or TransactionSequenceRepository()

    # ------------------------------------------------------------------
    # Manual journal CRUD
    # ------------------------------------------------------------------
    def create_manual(
        self,
        dto: ManualJournalCreateIn,
        *,
        actor_id: str,
        commit: bool = True,
    ) -> Transaction:
        fiscal_period_id = (
            self._transaction_service.resolve_fiscal_period(
                dto.transaction_date, dto.fiscal_period_id
            )
        )
        currency_code, exchange_rate = self._resolve_currency(
            dto.currency_code, dto.exchange_rate
        )
        self._validate_manual_lines(dto.lines, currency_code)
        year = dto.transaction_date.year
        transaction_number = (
            f"MJ-{year}-"
            f"{self._next_sequence_number(MANUAL_JOURNAL_SEQUENCE, year):04d}"
        )
        total_debit = _sum_manual(dto.lines, "DEBIT", currency_code)
        amount = _quantize_tx_amount(total_debit, currency_code)
        if amount <= 0:
            raise ValidationFailed("amount_must_be_positive")
        base_amount = quantize_journal(amount * exchange_rate)
        if base_amount <= 0:
            raise ValidationFailed("base_amount_must_be_positive")

        transaction = Transaction(
            transaction_number=transaction_number,
            transaction_date=dto.transaction_date,
            journal_template_id=None,
            fiscal_period_id=fiscal_period_id,
            amount=amount,
            currency_code=currency_code,
            exchange_rate=exchange_rate,
            base_amount=base_amount,
            description=dto.description,
            reference_number=dto.reference_number,
            notes=dto.notes,
            status="DRAFT",
        )
        self._transactions.add(transaction)
        self._flush()

        self._create_manual_entries(transaction, dto.lines)

        self._flush()
        audit_log(
            "journal_created",
            user_id=actor_id,
            resource=f"transactions/{transaction.id}",
            details={"number": transaction_number},
        )
        if commit:
            self._commit()
        return transaction

    def update_manual(
        self,
        transaction_id: str,
        dto: ManualJournalUpdateIn,
        *,
        actor_id: str,
    ) -> Transaction:
        transaction = self.get_manual(transaction_id)
        if transaction.status != "DRAFT":
            raise InvalidOperation("only_draft_can_be_edited")
        if transaction.journal_template_id is not None:
            raise InvalidOperation("not_a_manual_journal")

        data = dto.model_dump(
            by_alias=False,
            exclude_unset=True,
            exclude={
                "lines",
                "currency_code",
                "exchange_rate",
                "fiscal_period_id",
            },
        )
        nullable = {"reference_number", "notes"}
        for key, value in data.items():
            if value is None and key not in nullable:
                continue
            setattr(transaction, key, value)

        period_input = (
            dto.fiscal_period_id
            if "fiscal_period_id" in dto.model_fields_set
            else transaction.fiscal_period_id
        )
        transaction.fiscal_period_id = (
            self._transaction_service.resolve_fiscal_period(
                transaction.transaction_date, period_input
            )
        )

        lines_changed = (
            "lines" in dto.model_fields_set and dto.lines is not None
        )
        money_changed = bool(
            {"currency_code", "exchange_rate"} & dto.model_fields_set
        )
        if money_changed and not lines_changed:
            raise ValidationFailed("lines_required_for_currency_change")
        currency_code = transaction.currency_code
        exchange_rate = transaction.exchange_rate
        if money_changed:
            currency_code, exchange_rate = self._resolve_currency(
                dto.currency_code,
                dto.exchange_rate,
                current_currency=transaction.currency_code,
                current_rate=transaction.exchange_rate,
            )
        effective_currency = currency_code if money_changed else transaction.currency_code
        if lines_changed:
            self._validate_manual_lines(dto.lines, effective_currency)
        if money_changed:
            transaction.currency_code = currency_code
            transaction.exchange_rate = exchange_rate
        if lines_changed:
            for entry in list(transaction.entries):
                self._repo.delete(entry)
            self._flush()
            transaction.amount = _quantize_tx_amount(
                _sum_manual(dto.lines, "DEBIT", effective_currency),
                effective_currency,
            )
            if transaction.amount <= 0:
                raise ValidationFailed("amount_must_be_positive")
            self._create_manual_entries(transaction, dto.lines)

        self._flush()
        changed = set(data.keys())
        if lines_changed:
            changed.add("lines")
        for key in ("currency_code", "exchange_rate", "fiscal_period_id"):
            if key in dto.model_fields_set:
                changed.add(key)
        audit_log(
            "journal_updated",
            user_id=actor_id,
            resource=f"transactions/{transaction.id}",
            details={"changed": sorted(changed)},
        )
        self._commit()
        return transaction

    def post_manual(
        self,
        transaction_id: str,
        *,
        actor_id: str,
        check_period: bool = True,
        commit: bool = True,
    ) -> Transaction:
        transaction = self._transactions.get_for_update(
            transaction_id
        )
        if transaction is None:
            raise NotFound("transaction_not_found")
        if transaction.status != "DRAFT":
            raise InvalidOperation("only_draft_can_be_posted")
        if transaction.journal_template_id is not None:
            raise InvalidOperation("not_a_manual_journal")
        if check_period:
            transaction.fiscal_period_id = (
                self._transaction_service.resolve_fiscal_period(
                    transaction.transaction_date,
                    transaction.fiscal_period_id,
                )
            )
            self._transaction_service.assert_open_period(
                transaction.transaction_date
            )
        if len(transaction.entries) < 2:
            raise ValidationFailed("journal_entry_requires_two_lines")

        total_debit = _sum(transaction.entries, "debit_amount")
        total_credit = _sum(transaction.entries, "credit_amount")
        if total_debit != total_credit:
            raise InvalidOperation("journal_entry_not_balanced")

        year = transaction.transaction_date.year
        journal_base = (
            f"JE-{year}-"
            f"{self._next_sequence_number(JOURNAL_SEQUENCE, year):04d}"
        )
        for counter, entry in enumerate(transaction.entries, start=1):
            entry.journal_number = f"{journal_base}-{counter:02d}"
        self._flush()

        transaction.status = "POSTED"
        transaction.posted_at = _now()
        transaction.posted_by = actor_id
        self._flush()
        self._transaction_service.sync_tax_details(
            transaction, list(transaction.entries)
        )
        audit_log(
            "journal_posted",
            user_id=actor_id,
            resource=f"transactions/{transaction.id}",
            details={"number": transaction.transaction_number},
        )
        if commit:
            self._commit()
        return transaction

    def _resolve_currency(
        self,
        currency_code: str | None,
        exchange_rate: Decimal | None,
        *,
        current_currency: str | None = None,
        current_rate: Decimal | None = None,
    ) -> tuple[str, Decimal]:
        return self._transaction_service.resolve_currency(
            currency_code,
            exchange_rate,
            current_currency=current_currency,
            current_rate=current_rate,
        )

    def get_manual(self, transaction_id: str) -> Transaction:
        return self._transaction_service.get_transaction(transaction_id)

    def _validate_manual_lines(
        self, lines: list, currency_code: str | None = None
    ) -> None:
        if len(lines) < 2:
            raise ValidationFailed("journal_entry_requires_two_lines")
        total_debit = _sum_manual(lines, "DEBIT", currency_code)
        total_credit = _sum_manual(lines, "CREDIT", currency_code)
        if total_debit != total_credit:
            raise InvalidOperation("journal_entry_not_balanced")
        for line in lines:
            if _quantize_tx_amount(line.amount, currency_code) <= 0:
                raise ValidationFailed("amount_must_be_positive")
            account = self._accounts.get(line.account_id)
            assert_linkable(account)

    def _create_manual_entries(
        self,
        transaction: Transaction,
        lines: list,
    ) -> None:
        placeholder = f"{transaction.transaction_number}"
        rate = _base_rate(transaction)
        entries: list[JournalEntry] = []
        for counter, line in enumerate(lines, start=1):
            amount = quantize_journal(
                _quantize_tx_amount(
                    line.amount, transaction.currency_code
                )
                * rate
            )
            if amount <= 0:
                raise ValidationFailed("amount_must_be_positive")
            if line.position == "DEBIT":
                entry = JournalEntry(
                    journal_number=f"{placeholder}-{counter:02d}",
                    account_id=line.account_id,
                    debit_amount=amount,
                    credit_amount=Decimal("0"),
                )
            else:
                entry = JournalEntry(
                    journal_number=f"{placeholder}-{counter:02d}",
                    account_id=line.account_id,
                    debit_amount=Decimal("0"),
                    credit_amount=amount,
                )
            entries.append(entry)
        absorb_rounding_residual(
            entries, ["manual"] * len(entries)
        )
        for entry in entries:
            entry.transaction_id = transaction.id
            self._repo.add(entry)
        total_debit = _sum(entries, "debit_amount")
        total_credit = _sum(entries, "credit_amount")
        if total_debit != total_credit:
            raise InvalidOperation("journal_entry_not_balanced")
        transaction.base_amount = total_debit
        self._flush()

    def _next_sequence_number(self, sequence_type: str, year: int) -> int:
        sequence = self._sequences.get_for_update(sequence_type, year)
        if sequence is None:
            sequence = TransactionSequence(
                sequence_type=sequence_type,
                year=year,
                last_number=0,
            )
            self._sequences.add(sequence)
            self._flush()
        sequence.last_number += 1
        self._flush()
        return sequence.last_number

    # ------------------------------------------------------------------
    # Journal list & GL
    # ------------------------------------------------------------------
    def list_posted(
        self,
        *,
        search: str | None = None,
        account_id: str | None = None,
        page: int = 1,
        per_page: int = 20,
    ) -> tuple[list[JournalEntry], int]:
        return self._repo.list_posted(
            search=search,
            account_id=account_id,
            page=page,
            per_page=per_page,
        )

    def get_account_gl(
        self,
        account_id: str,
        *,
        from_date=None,
        to_date=None,
    ) -> GLOut:
        account = self._accounts.get(account_id)
        if account is None:
            raise NotFound("account_not_found")

        before = (
            self._repo.find_posted_only_by_account_before(
                account_id, from_date
            )
            if from_date
            else []
        )
        opening_net = _sum(before, "debit_amount") - _sum(
            before, "credit_amount"
        )
        opening = (
            opening_net
            if account.normal_balance == "DEBIT"
            else -opening_net
        )

        in_range = self._repo.find_posted_only_by_account(
            account_id, from_date=from_date, to_date=to_date
        )
        running = opening
        entry_outs: list[GLEntryOut] = []
        for entry in in_range:
            net = entry.debit_amount - entry.credit_amount
            running += net if account.normal_balance == "DEBIT" else -net
            entry_outs.append(
                GLEntryOut(
                    journal_number=entry.journal_number,
                    transaction_date=entry.transaction.transaction_date,
                    debit_amount=entry.debit_amount,
                    credit_amount=entry.credit_amount,
                    running_balance=running,
                )
            )

        return GLOut(
            account_id=account.id,
            account_code=account.account_code,
            account_name=account.name,
            normal_balance=account.normal_balance,
            opening_balance=opening,
            closing_balance=running,
            entries=entry_outs,
        )


class DocumentPostingService:
    """Bridge operasional ke akuntansi: compose DRAFT dari template.

    Dipakai Fase 4-8 (inventory, production, invoice, bill, bank
    recon) untuk membuat DRAFT transaction dengan resolusi
    ``account_hint`` ke akun konkret dan backlink dokumen sumber.
    """

    def __init__(
        self,
        transactions: TransactionService | None = None,
    ):
        self._transactions = transactions or TransactionService()

    def create_draft_from_template(
        self,
        *,
        template,
        transaction_date,
        amount: Decimal,
        description: str,
        hints: dict[str, str],
        variables: dict[str, Decimal] | None = None,
        source_document_type: str,
        source_document_id: str,
        reference_number: str | None = None,
        notes: str | None = None,
        actor_id: str,
        commit: bool = True,
        allowed_hints: frozenset[str] | None = None,
    ) -> Transaction:
        mappings: list[AccountMappingIn] = []
        for line in template.lines:
            if (
                allowed_hints is not None
                and (line.account_hint or "") not in allowed_hints
            ):
                continue
            if line.account_hint:
                account_id = hints.get(line.account_hint)
                if account_id is not None:
                    mappings.append(
                        AccountMappingIn(
                            templateLineId=line.id, accountId=account_id
                        )
                    )
                    continue
                if line.account_id is None:
                    # Hint tak terpetakan (mis. BANK) dilewati
                    # saat compose - posting ikut menyesuaikan
                    # (line tanpa akun di-skip), selama hasilnya
                    # seimbang; kalau semua line di-skip, posting
                    # gagal account_not_specified_for_line.
                    continue

        if source_document_type and source_document_type.upper() not in (
            "INVOICE",
            "BILL",
            "CASHIER_SALE",
            "PRODUCTION_ORDER",
        ):
            existing = [
                transaction
                for transaction in self._transactions.find_by_document(
                    source_type=source_document_type,
                    source_id=source_document_id,
                )
                if transaction.status in ("DRAFT", "POSTED")
            ]
            if existing:
                raise Conflict("document_already_posted")
            if self._transactions.find_posted_by_document(
                source_type=source_document_type,
                source_id=source_document_id,
            ):
                raise Conflict("document_already_posted")

        fiscal_period_id = self._transactions.resolve_fiscal_period(
            transaction_date, None, allow_auto=True
        )
        payload = TransactionCreateIn(
            templateId=template.id,
            transactionDate=transaction_date,
            fiscalPeriodId=fiscal_period_id,
            amount=amount,
            description=description,
            referenceNumber=reference_number,
            notes=notes,
            accountMappings=mappings,
            variables=variables or {},
        )
        return self._transactions.create(
            payload,
            actor_id=actor_id,
            commit=commit,
            source_document_type=source_document_type,
            source_document_id=source_document_id,
        )

    def post_draft(
        self,
        transaction_id: str,
        *,
        actor_id: str,
        commit: bool = True,
    ) -> bool:
        """Post best-effort DRAFT → POSTED. Return False = tetap DRAFT."""
        return self._transactions.try_post(
            transaction_id, actor_id=actor_id, commit=commit
        )

    def void_for_document(
        self,
        *,
        source_type: str,
        source_id: str,
        actor_id: str,
        reason: str = "CANCELLED",
        commit: bool = True,
    ) -> int:
        """Void POSTED transaction yang dibuat dari dokumen.

        Dipakai saat dokumen sumber dibatalkan: voucher yang sudah
        POSTED harus dibalik, bukan hanya dihapus draft-nya.
        """
        voided = 0
        for transaction in self._transactions.find_by_document(
            source_type=source_type, source_id=source_id
        ):
            if transaction.status != "POSTED":
                continue
            self._transactions.void(
                transaction.id,
                TransactionVoidIn(reason=reason),
                actor_id=actor_id,
                commit=False,
                allow_document=True,
            )
            voided += 1
        if voided and commit:
            self._transactions.commit_pending()
        return voided

    def delete_drafts_for_document(
        self,
        *,
        source_type: str,
        source_id: str,
        actor_id: str,
        commit: bool = True,
    ) -> int:
        """Hapus DRAFT transaction yang dibuat dari dokumen.

        Dipakai saat dokumen sumber dibatalkan: draft GL
        tidak boleh tertinggal dan masih bisa di-post.
        """
        return self._transactions.delete_drafts_for_document(
            source_type=source_type,
            source_id=source_id,
            actor_id=actor_id,
            commit=commit,
        )



def _quantize_tx_amount(
    value: Decimal, currency_code: str | None
) -> Decimal:
    base = get_money_config().currency_code
    code = (currency_code or base).strip().upper() or base
    if code == base:
        return quantize_journal(value)
    return quantize_currency(value, code)


def _base_rate(transaction: Transaction) -> Decimal:
    base = get_money_config().currency_code
    code = (transaction.currency_code or base).strip().upper()
    if code == base:
        return Decimal("1")
    return transaction.exchange_rate or Decimal("1")


def _sum_manual(
    lines: list, position: str, currency_code: str | None = None
) -> Decimal:
    return sum(
        (
            _quantize_tx_amount(line.amount, currency_code)
            for line in lines
            if line.position == position
        ),
        Decimal("0"),
    )


__all__ = [
    "DocumentPostingService",
    "JournalEntryService",
    "TransactionService",
]
