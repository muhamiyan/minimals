"""Company domain service — single-row config + bridge account validation."""
from __future__ import annotations

from datetime import UTC, datetime

from app.coa.repositories import CoaRepository
from app.coa.validation import assert_linkable
from app.company.dto import (
    CompanyUpdateIn,
    FiscalPeriodCreateIn,
    FiscalPeriodUpdateIn,
)
from app.company.models import CompanyConfig, FiscalPeriod
from app.company.money import clear_money_config_cache, quantize_journal
from app.company.repositories import (
    CompanyRepository,
    FiscalPeriodRepository,
)
from app.infra.audit import log as audit_log
from framework.base.service import ServiceBase
from framework.exceptions import (
    Conflict,
    InvalidOperation,
    NotFound,
    ValidationFailed,
)


class CompanyService(ServiceBase[CompanyRepository]):
    repository_class = CompanyRepository
    REQUIRED_FIELDS = (
        "company_name",
        "fiscal_year_start_month",
        "currency_code",
        "money_fraction_digits",
        "rounding_mode",
        "date_format",
    )

    def __init__(
        self,
        repo: CompanyRepository | None = None,
        accounts: CoaRepository | None = None,
    ):
        super().__init__(repo)
        self._accounts = accounts or CoaRepository()

    def get_config(self) -> CompanyConfig:
        config = self._repo.find_singleton()
        if config is not None:
            return config
        return CompanyConfig(
            company_name="",
            fiscal_year_start_month=1,
            fiscal_year_required=False,
            currency_code="IDR",
            money_fraction_digits=2,
            rounding_mode="HALF_UP",
            date_format="dd-mm-yyyy",
        )

    def update(self, dto: CompanyUpdateIn, *, actor_id: str) -> CompanyConfig:
        clear_money_config_cache()
        config = self._repo.find_singleton()
        if config is None:
            config = CompanyConfig()
            self._repo.add(config)

        data = dto.model_dump(by_alias=False, exclude_unset=True)
        for key, value in data.items():
            if value is None and key in self.REQUIRED_FIELDS:
                continue
            setattr(config, key, value)

        self._validate_bridge_accounts(config)
        self._validate_bridge_account_types(data)
        self._flush()
        audit_log(
            "company_config_updated",
            user_id=actor_id,
            resource="company",
            details={"changed": sorted(data.keys())},
        )
        self._commit()
        clear_money_config_cache()
        return config

    def _validate_bridge_accounts(self, config: CompanyConfig) -> None:
        for field_name in (
            *CompanyConfig.BRIDGE_FIELDS,
            "retained_earnings_account_id",
        ):
            account_id = getattr(config, field_name)
            if account_id is None:
                continue
            if self._accounts.get(account_id) is None:
                raise NotFound("account_not_found")

    def _validate_bridge_account_types(self, data: dict) -> None:
        """Validasi tipe akun bridge yang sedang ditulis.

        Akun bridge punya peran akuntansi tetap:
        piutang/tax masukan/persediaan/kas = ASSET, hutang/
        tax keluaran = LIABILITY, HPP = EXPENSE,
        penjualan = REVENUE. Hanya field yang ada di
        payload yang divalidasi.
        """
        expected_types = {
            "receivable_account_id": "ASSET",
            "payable_account_id": "LIABILITY",
            "output_tax_account_id": "LIABILITY",
            "input_tax_account_id": "ASSET",
            "default_inventory_account_id": "ASSET",
            "default_cogs_account_id": "EXPENSE",
            "default_sales_account_id": "REVENUE",
            "default_cash_account_id": "ASSET",
            "retained_earnings_account_id": "EQUITY",
        }
        for field_name, account_type in expected_types.items():
            account_id = data.get(field_name)
            if account_id is None:
                continue
            assert_linkable(
                self._accounts.get(account_id),
                account_type=account_type,
            )


class FiscalPeriodService(ServiceBase[FiscalPeriodRepository]):
    repository_class = FiscalPeriodRepository

    def __init__(
        self,
        repo: FiscalPeriodRepository | None = None,
        company: CompanyRepository | None = None,
        accounts: CoaRepository | None = None,
    ):
        super().__init__(repo)
        self._company = company or CompanyRepository()
        self._accounts = accounts or CoaRepository()

    def list_periods(self) -> list[FiscalPeriod]:
        return self._repo.list_periods()

    def get_period(self, period_id: str) -> FiscalPeriod:
        period = self._repo.get(period_id)
        if period is None:
            raise NotFound("fiscal_period_not_found")
        return period

    def create(
        self, dto: FiscalPeriodCreateIn, *, actor_id: str
    ) -> FiscalPeriod:
        self._validate_range(dto.start_date, dto.end_date)
        if self._repo.find_overlapping(
            dto.start_date, dto.end_date
        ) is not None:
            raise Conflict("fiscal_period_overlap")
        period = FiscalPeriod(
            name=dto.name.strip(),
            start_date=dto.start_date,
            end_date=dto.end_date,
            status="OPEN",
        )
        self._repo.add(period)
        self._flush()
        audit_log(
            "fiscal_period_created",
            user_id=actor_id,
            resource=f"fiscal-periods/{period.id}",
            details={"name": period.name},
        )
        self._commit()
        return period

    def update(
        self,
        period_id: str,
        dto: FiscalPeriodUpdateIn,
        *,
        actor_id: str,
    ) -> FiscalPeriod:
        period = self.get_period(period_id)
        start_date = dto.start_date or period.start_date
        end_date = dto.end_date or period.end_date
        self._validate_range(start_date, end_date)
        dates_changed = (
            start_date != period.start_date
            or end_date != period.end_date
        )
        if dates_changed and (
            self._repo.has_transactions(
                period.start_date, period.end_date
            )
            or self._repo.has_transactions(start_date, end_date)
        ):
            raise Conflict("fiscal_period_has_transactions")
        if dates_changed and self._repo.find_overlapping(
            start_date, end_date, exclude_id=period.id
        ) is not None:
            raise Conflict("fiscal_period_overlap")
        if dto.name is not None:
            period.name = dto.name.strip()
        period.start_date = start_date
        period.end_date = end_date
        self._flush()
        audit_log(
            "fiscal_period_updated",
            user_id=actor_id,
            resource=f"fiscal-periods/{period.id}",
            details={"name": period.name},
        )
        self._commit()
        return period

    def close(self, period_id: str, *, actor_id: str) -> FiscalPeriod:
        period = self._repo.get_for_update(period_id)
        if period is None:
            raise NotFound("fiscal_period_not_found")
        if period.status == "CLOSED":
            raise InvalidOperation("fiscal_period_already_closed")
        if period.closing_transaction_id is not None:
            from app.transactions.services import TransactionService

            try:
                existing = TransactionService().get_transaction(
                    period.closing_transaction_id
                )
            except NotFound:
                existing = None
            if existing is None or existing.status != "POSTED":
                period.closing_transaction_id = None
        try:
            if period.closing_transaction_id is None:
                closing = self._create_closing_entry(
                    period, actor_id=actor_id
                )
                if closing is not None:
                    period.closing_transaction_id = closing.id
            period.status = "CLOSED"
            period.closed_at = datetime.now(UTC)
            period.closed_by = actor_id
            self._flush()
            audit_log(
                "fiscal_period_closed",
                user_id=actor_id,
                resource=f"fiscal-periods/{period.id}",
                details={"name": period.name},
            )
            self._commit()
        except Exception:
            self._rollback()
            raise
        return period

    def reopen(self, period_id: str, *, actor_id: str) -> FiscalPeriod:
        period = self._repo.get_for_update(period_id)
        if period is None:
            raise NotFound("fiscal_period_not_found")
        if period.status == "OPEN":
            raise InvalidOperation("fiscal_period_already_open")
        try:
            period.status = "OPEN"
            period.closed_at = None
            period.closed_by = None
            self._flush()
            if period.closing_transaction_id is not None:
                from app.transactions.dto import TransactionVoidIn
                from app.transactions.services import TransactionService

                service = TransactionService()
                try:
                    closing = service.get_transaction(
                        period.closing_transaction_id
                    )
                except NotFound:
                    closing = None
                if closing is not None and closing.status == "POSTED":
                    service.void(
                        closing.id,
                        TransactionVoidIn(reason="OTHER"),
                        actor_id=actor_id,
                        check_period=False,
                        commit=False,
                        allow_closing=True,
                    )
                elif closing is not None and closing.status == "DRAFT":
                    service.delete(
                        closing.id, actor_id=actor_id, commit=False
                    )
                period.closing_transaction_id = None
                self._flush()
            audit_log(
                "fiscal_period_reopened",
                user_id=actor_id,
                resource=f"fiscal-periods/{period.id}",
                details={"name": period.name},
            )
            self._commit()
        except Exception:
            self._rollback()
            raise
        return period

    def delete(self, period_id: str, *, actor_id: str) -> None:
        period = self.get_period(period_id)
        if period.status == "CLOSED":
            raise InvalidOperation("fiscal_period_closed_cannot_delete")
        if self._repo.has_transactions(
            period.start_date, period.end_date
        ):
            raise Conflict("fiscal_period_has_transactions")
        self._repo.delete(period)
        audit_log(
            "fiscal_period_deleted",
            user_id=actor_id,
            resource=f"fiscal-periods/{period_id}",
            details={"name": period.name},
        )
        self._commit()

    def _create_closing_entry(
        self, period: FiscalPeriod, *, actor_id: str
    ):
        """Zero revenue/expense balances into equity for the period."""
        from decimal import Decimal

        from sqlalchemy import func

        from app.coa.models import ChartOfAccount
        from app.transactions.dto import (
            ManualJournalCreateIn,
            ManualLineIn,
        )
        from app.transactions.models import JournalEntry, Transaction
        from app.transactions.services import JournalEntryService
        from framework.extensions import db

        zero = Decimal("0")
        rows = (
            db.session.query(
                ChartOfAccount,
                func.coalesce(
                    func.sum(
                        JournalEntry.credit_amount
                        - JournalEntry.debit_amount
                    ),
                    0,
                ),
            )
            .join(
                JournalEntry,
                JournalEntry.account_id == ChartOfAccount.id,
            )
            .join(
                Transaction,
                Transaction.id == JournalEntry.transaction_id,
            )
            .filter(
                Transaction.status == "POSTED",
                ~Transaction.id.in_(
                    db.session.query(FiscalPeriod.closing_transaction_id).filter(
                        FiscalPeriod.closing_transaction_id.isnot(None)
                    )
                ),
                Transaction.transaction_date >= period.start_date,
                Transaction.transaction_date <= period.end_date,
                ChartOfAccount.account_type.in_(
                    ("REVENUE", "EXPENSE")
                ),
            )
            .group_by(ChartOfAccount)
            .all()
        )
        lines: list[ManualLineIn] = []
        net = zero
        for account, signed in rows:
            signed = quantize_journal(Decimal(str(signed or 0)))
            if signed == zero:
                continue
            # signed = credit - debit. Positive balance is cleared with
            # a debit line, negative balance with a credit line — this
            # also handles contra revenue/expense accounts.
            if signed > zero:
                lines.append(
                    ManualLineIn(
                        account_id=account.id,
                        position="DEBIT",
                        amount=signed,
                    )
                )
            else:
                lines.append(
                    ManualLineIn(
                        account_id=account.id,
                        position="CREDIT",
                        amount=-signed,
                    )
                )
            net += signed
        if not lines:
            return None
        config = self._company.find_singleton()
        equity = None
        if config is not None and config.retained_earnings_account_id:
            equity = self._accounts.get(
                config.retained_earnings_account_id
            )
        if equity is None and net != zero:
            raise InvalidOperation(
                "retained_earnings_account_not_configured"
            )
        if net > zero:
            lines.append(
                ManualLineIn(
                    account_id=equity.id,
                    position="CREDIT",
                    amount=net,
                )
            )
        elif net < zero:
            lines.append(
                ManualLineIn(
                    account_id=equity.id,
                    position="DEBIT",
                    amount=-net,
                )
            )
        journal = JournalEntryService()
        transaction = journal.create_manual(
            ManualJournalCreateIn(
                transaction_date=period.end_date,
                fiscal_period_id=period.id,
                description=f"Closing {period.name}",
                notes="Fiscal period closing",
                lines=lines,
            ),
            actor_id=actor_id,
            commit=False,
        )
        journal.post_manual(
            transaction.id,
            actor_id=actor_id,
            check_period=False,
            commit=False,
        )
        return transaction

    @staticmethod
    def _validate_range(start_date, end_date) -> None:
        if start_date > end_date:
            raise ValidationFailed("date_range_invalid")


__all__ = ["CompanyService", "FiscalPeriodService"]
