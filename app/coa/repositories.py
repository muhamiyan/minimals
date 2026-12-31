"""COA domain repositories — query & persistence, tanpa commit."""
from __future__ import annotations

from decimal import Decimal

from sqlalchemy import inspect, or_, text

from app.coa.models import ChartOfAccount
from framework.base.repository import RepositoryBase
from framework.extensions import db


class CoaRepository(RepositoryBase[ChartOfAccount]):
    model = ChartOfAccount

    REFERENCE_CHECKS: list[tuple[str, str]] = [
        ("company_config", "receivable_account_id"),
        ("company_config", "payable_account_id"),
        ("company_config", "output_tax_account_id"),
        ("company_config", "input_tax_account_id"),
        ("company_config", "default_inventory_account_id"),
        ("company_config", "default_cogs_account_id"),
        ("company_config", "default_sales_account_id"),
        ("company_config", "default_cash_account_id"),
        ("company_config", "retained_earnings_account_id"),
        ("products", "inventory_account_id"),
        ("products", "cogs_account_id"),
        ("products", "sales_account_id"),
        ("vendors", "default_expense_account_id"),
        ("company_bank_accounts", "account_id"),
        ("bill_lines", "expense_account_id"),
        (
            "asset_categories",
            "asset_account_id",
        ),
        (
            "asset_categories",
            "accumulated_depreciation_account_id",
        ),
        (
            "asset_categories",
            "depreciation_expense_account_id",
        ),
    ]

    def is_referenced(self, account_id: str) -> bool:
        """Delete guard: akun dipakai sebagai link di tabel lain."""
        inspector = inspect(db.engine)
        for table, column in self.REFERENCE_CHECKS:
            if not inspector.has_table(table):
                continue
            hit = db.session.execute(
                text(
                    f"SELECT 1 FROM {table} "
                    f"WHERE {column} = :aid LIMIT 1"
                ),
                {"aid": account_id},
            ).first()
            if hit is not None:
                return True
        return False

    def find_by_code(self, account_code: str) -> ChartOfAccount | None:
        return self.find_one(account_code=account_code)

    def child_codes(self, parent_id: str) -> set[str]:
        rows = (
            db.session.query(ChartOfAccount.account_code)
            .filter(ChartOfAccount.parent_id == parent_id)
            .all()
        )
        return {row[0] for row in rows}

    def all_codes(self) -> set[str]:
        rows = db.session.query(ChartOfAccount.account_code).all()
        return {row[0] for row in rows}

    def has_journal_activity(self) -> bool:
        """True kalau ada jurnal dengan nilai debit/credit (buku sudah terpakai)."""
        from app.transactions.models import JournalEntry, Transaction

        return (
            db.session.query(JournalEntry.id)
            .join(
                Transaction,
                Transaction.id == JournalEntry.transaction_id,
            )
            .filter(
                Transaction.status == "POSTED",
                (JournalEntry.debit_amount != 0) | (JournalEntry.credit_amount != 0),
            )
            .limit(1)
            .first()
            is not None
        )

    def entry_sums_by_account(self) -> dict[str, Decimal]:
        """Jumlah (debit - credit) per akun dari seluruh jurnal."""
        from sqlalchemy import func

        from app.transactions.models import JournalEntry, Transaction

        rows = (
            db.session.query(
                JournalEntry.account_id,
                func.coalesce(func.sum(JournalEntry.debit_amount - JournalEntry.credit_amount), 0),
            )
            .join(
                Transaction,
                Transaction.id == JournalEntry.transaction_id,
            )
            .filter(Transaction.status == "POSTED")
            .group_by(JournalEntry.account_id)
            .all()
        )
        return {account_id: Decimal(str(total)) for account_id, total in rows}

    def list_accounts(
        self, *, search: str | None = None, page: int = 1, per_page: int = 20
    ) -> tuple[list[ChartOfAccount], int]:
        q = db.session.query(ChartOfAccount)
        if search:
            like = f"%{search}%"
            q = q.filter(
                or_(
                    ChartOfAccount.account_code.ilike(like),
                    ChartOfAccount.name.ilike(like),
                )
            )
        total = q.count()
        items = (
            q.order_by(ChartOfAccount.account_code)
            .offset((page - 1) * per_page)
            .limit(per_page)
            .all()
        )
        return items, total

    def count_children(self, parent_id: str) -> int:
        return self.count(parent_id=parent_id)

    def recompute_levels(self, account: ChartOfAccount) -> None:
        from collections import deque

        queue: deque[ChartOfAccount] = deque([account])
        visited: set[str] = {account.id}
        while queue:
            node = queue.popleft()
            for child in self.find(parent_id=node.id):
                child.level = node.level + 1
                if child.id not in visited:
                    visited.add(child.id)
                    queue.append(child)


__all__ = ["CoaRepository"]
