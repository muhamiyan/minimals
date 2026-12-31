"""Transactions domain repositories — query & persistence, tanpa commit."""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import func, or_

from app.templates.models import JournalTemplate
from app.transactions.models import (
    DraftTransaction,
    JournalEntry,
    Transaction,
    TransactionAccountMapping,
    TransactionSequence,
    TransactionVariable,
)
from framework.base.repository import RepositoryBase
from framework.extensions import db


class TransactionRepository(RepositoryBase[Transaction]):
    model = Transaction

    def find_by_number(self, number: str) -> Transaction | None:
        return self.find_one(transaction_number=number)

    def get_for_update(self, id: str) -> Transaction | None:
        return (
            db.session.query(Transaction)
            .filter(Transaction.id == id)
            .with_for_update(of=Transaction)
            .first()
        )

    def find_drafts_for_document(
        self, *, source_type: str, source_id: str
    ) -> list[Transaction]:
        return (
            db.session.query(Transaction)
            .filter(
                Transaction.status == "DRAFT",
                Transaction.source_document_type
                == source_type.upper(),
                Transaction.source_document_id == source_id,
            )
            .all()
        )

    def find_by_document(
        self, *, source_type: str, source_id: str
    ) -> list[Transaction]:
        return (
            db.session.query(Transaction)
            .filter(
                Transaction.source_document_type
                == source_type.upper(),
                Transaction.source_document_id == source_id,
            )
            .all()
        )

    def find_posted_by_document(
        self, *, source_type: str, source_id: str
    ) -> list[Transaction]:
        return (
            db.session.query(Transaction)
            .filter(
                Transaction.status == "POSTED",
                Transaction.source_document_type
                == source_type.upper(),
                Transaction.source_document_id == source_id,
            )
            .all()
        )

    def list_transactions(
        self,
        *,
        search: str | None = None,
        status: str | None = None,
        category: str | None = None,
        from_date: date | None = None,
        to_date: date | None = None,
        source_type: str | None = None,
        page: int = 1,
        per_page: int = 20,
    ) -> tuple[list[Transaction], int]:
        q = db.session.query(Transaction)
        if status:
            q = q.filter(Transaction.status == status.upper())
        if category:
            q = q.join(
                JournalTemplate,
                Transaction.journal_template_id == JournalTemplate.id,
            ).filter(JournalTemplate.category == category.upper())
        if from_date:
            q = q.filter(Transaction.transaction_date >= from_date)
        if to_date:
            q = q.filter(Transaction.transaction_date <= to_date)
        if source_type:
            q = q.filter(
                Transaction.source_document_type == source_type.upper()
            )
        if search:
            like = f"%{search}%"
            q = q.filter(
                or_(
                    Transaction.description.ilike(like),
                    Transaction.reference_number.ilike(like),
                    Transaction.transaction_number.ilike(like),
                )
            )
        total = q.count()
        items = (
            q.order_by(Transaction.created_on.desc(), Transaction.id)
            .offset((page - 1) * per_page)
            .limit(per_page)
            .all()
        )
        return items, total

    def find_drafts_from_documents(
        self,
        *,
        search: str | None = None,
        page: int = 1,
        per_page: int = 20,
    ) -> tuple[list[Transaction], int]:
        q = db.session.query(Transaction).filter(
            Transaction.status == "DRAFT",
            Transaction.source_document_type.isnot(None),
        )
        if search:
            like = f"%{search}%"
            q = q.filter(
                or_(
                    Transaction.description.ilike(like),
                    Transaction.source_document_type.ilike(like),
                )
            )
        total = q.count()
        items = (
            q.order_by(Transaction.created_on.desc(), Transaction.id)
            .offset((page - 1) * per_page)
            .limit(per_page)
            .all()
        )
        return items, total


class JournalEntryRepository(RepositoryBase[JournalEntry]):
    model = JournalEntry

    def _ledger_query(
        self, account_id: str | None = None, *, include_void: bool = True
    ):
        statuses = ("POSTED", "VOID") if include_void else ("POSTED",)
        q = (
            db.session.query(JournalEntry)
            .join(Transaction, JournalEntry.transaction_id == Transaction.id)
            .filter(Transaction.status.in_(statuses))
        )
        if account_id:
            q = q.filter(JournalEntry.account_id == account_id)
        return q

    def list_posted(
        self,
        *,
        search: str | None = None,
        account_id: str | None = None,
        page: int = 1,
        per_page: int = 20,
    ) -> tuple[list[JournalEntry], int]:
        q = self._ledger_query(account_id, include_void=False)
        if search:
            like = f"%{search}%"
            q = q.filter(JournalEntry.journal_number.ilike(like))
        total = q.count()
        items = (
            q.order_by(
                Transaction.transaction_date.desc(),
                JournalEntry.journal_number.desc(),
            )
            .offset((page - 1) * per_page)
            .limit(per_page)
            .all()
        )
        return items, total

    def find_posted_by_account(
        self,
        account_id: str,
        *,
        from_date: date | None = None,
        to_date: date | None = None,
    ) -> list[JournalEntry]:
        q = self._ledger_query(account_id)
        if from_date:
            q = q.filter(Transaction.transaction_date >= from_date)
        if to_date:
            q = q.filter(Transaction.transaction_date <= to_date)
        return q.order_by(
            Transaction.transaction_date, JournalEntry.journal_number
        ).all()

    def find_posted_by_account_before(
        self, account_id: str, before_date: date
    ) -> list[JournalEntry]:
        q = self._ledger_query(account_id).filter(
            Transaction.transaction_date < before_date
        )
        return q.order_by(
            Transaction.transaction_date, JournalEntry.journal_number
        ).all()

    def find_posted_only_by_account(
        self,
        account_id: str,
        *,
        from_date: date | None = None,
        to_date: date | None = None,
    ) -> list[JournalEntry]:
        q = self._ledger_query(account_id, include_void=False)
        if from_date:
            q = q.filter(Transaction.transaction_date >= from_date)
        if to_date:
            q = q.filter(Transaction.transaction_date <= to_date)
        return q.order_by(
            Transaction.transaction_date, JournalEntry.journal_number
        ).all()

    def find_posted_only_by_account_before(
        self, account_id: str, before_date: date
    ) -> list[JournalEntry]:
        q = self._ledger_query(account_id, include_void=False).filter(
            Transaction.transaction_date < before_date
        )
        return q.order_by(
            Transaction.transaction_date, JournalEntry.journal_number
        ).all()

    def find_by_transaction(self, transaction_id: str) -> list[JournalEntry]:
        """Entri jurnal milik satu transaksi — untuk verifikasi posting."""
        return (
            db.session.query(JournalEntry)
            .filter(JournalEntry.transaction_id == transaction_id)
            .all()
        )

    def sum_for_account_by_transactions(
        self, account_id: str, transaction_ids: list[str]
    ) -> tuple[Decimal, Decimal]:
        """Î£ (debit, credit) pada akun GL untuk transaksi tertentu.

        Dipakai laporan rekonsiliasi bank: total jurnal buku
        dari transaksi BOOK_ONLY.
        """
        if not transaction_ids:
            return Decimal("0"), Decimal("0")
        row = (
            db.session.query(
                func.coalesce(
                    func.sum(JournalEntry.debit_amount), 0
                ),
                func.coalesce(
                    func.sum(JournalEntry.credit_amount), 0
                ),
            )
            .filter(
                JournalEntry.account_id == account_id,
                JournalEntry.transaction_id.in_(transaction_ids),
            )
            .one()
        )
        return Decimal(row[0]), Decimal(row[1])

    def count_for_account(self, account_id: str) -> int:
        return (
            db.session.query(func.count(JournalEntry.id))
            .filter(JournalEntry.account_id == account_id)
            .scalar()
            or 0
        )


class TransactionAccountMappingRepository(
    RepositoryBase[TransactionAccountMapping]
):
    model = TransactionAccountMapping

    def count_for_account(self, account_id: str) -> int:
        return (
            db.session.query(
                func.count(TransactionAccountMapping.id)
            )
            .filter(
                TransactionAccountMapping.account_id
                == account_id
            )
            .scalar()
            or 0
        )

    def find_for_transaction(
        self, transaction_id: str
    ) -> list[TransactionAccountMapping]:
        return self.find(transaction_id=transaction_id)

    def find_for_line(
        self, transaction_id: str, template_line_id: str
    ) -> TransactionAccountMapping | None:
        return self.find_one(
            transaction_id=transaction_id, template_line_id=template_line_id
        )


class TransactionVariableRepository(RepositoryBase[TransactionVariable]):
    model = TransactionVariable

    def find_for_transaction(self, transaction_id: str) -> list[
        TransactionVariable
    ]:
        return self.find(transaction_id=transaction_id)


class TransactionSequenceRepository(RepositoryBase[TransactionSequence]):
    model = TransactionSequence

    def get_for_update(
        self, sequence_type: str, year: int
    ) -> TransactionSequence | None:
        return (
            db.session.query(TransactionSequence)
            .filter_by(sequence_type=sequence_type, year=year)
            .with_for_update()
            .first()
        )


class DraftTransactionRepository(RepositoryBase[DraftTransaction]):
    model = DraftTransaction

    def unlink_for_transaction(self, transaction_id: str) -> None:
        db.session.query(DraftTransaction).filter(
            DraftTransaction.transaction_id == transaction_id
        ).update({DraftTransaction.transaction_id: None})


__all__ = [
    "DraftTransactionRepository",
    "JournalEntryRepository",
    "TransactionAccountMappingRepository",
    "TransactionRepository",
    "TransactionSequenceRepository",
    "TransactionVariableRepository",
]
