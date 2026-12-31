"""JournalBalancer — absorpsi residual pembulatan (spec §5).

FormulaEvaluator membulatkan tiap line ke rupiah penuh, sehingga
template multi-line dengan formula division bisa menghasilkan selisih
±1 rupiah antara Σdebit dan Σkredit. Absorpsi:

1. ``diff == 0`` → tidak perlu diserap
2. ``|diff| > jumlah entries`` → terlalu besar, biarkan
   ``validateJournalBalance`` menolak sebagai error template nyata
3. Serap ke line **turunan** (formula bukan ``amount``) dengan
   magnitude terbesar di sisi yang lebih ringan — line input
   (formula ``amount``) dilindungi karena harus persis sama dengan
   bukti bank
4. Tidak ada kandidat → tidak diserap
"""
from __future__ import annotations

from decimal import Decimal

from app.transactions.models import JournalEntry


def absorb_rounding_residual(
    entries: list[JournalEntry],
    formulas: list[str | None],
) -> None:
    """Absorb a ±rounding residual into a derived journal entry.

    Mutates ``entries`` in place. ``formulas`` is aligned with
    ``entries`` (``None`` for entries without a formula, e.g.
    manual journal lines).
    """
    total_debit = sum((entry.debit_amount for entry in entries), Decimal("0"))
    total_credit = sum(
        (entry.credit_amount for entry in entries), Decimal("0")
    )
    diff = total_debit - total_credit
    if diff == 0:
        return
    if abs(diff) > len(entries):
        return

    # ``diff > 0`` means debits are heavier, so add to a derived
    # credit line. A round-up on the credit side has the opposite
    # sign; if no lighter side can absorb it, reduce the biggest
    # derived line on the heavier side instead.
    increase_credit = diff > 0
    best_index: int | None = None
    best_magnitude = Decimal("0")

    for index, (entry, formula) in enumerate(zip(entries, formulas)):
        if formula is None or formula.strip() == "amount":
            continue
        on_credit_side = entry.credit_amount > 0
        if on_credit_side != increase_credit:
            continue
        magnitude = entry.credit_amount if increase_credit else entry.debit_amount
        if magnitude > best_magnitude:
            best_magnitude = magnitude
            best_index = index

    if best_index is not None:
        target = entries[best_index]
        if increase_credit:
            target.credit_amount += abs(diff)
        else:
            target.debit_amount += abs(diff)
        return

    best_index = None
    best_magnitude = Decimal("0")
    for index, (entry, formula) in enumerate(zip(entries, formulas)):
        if formula is None or formula.strip() == "amount":
            continue
        on_credit_side = entry.credit_amount > 0
        if on_credit_side == increase_credit:
            continue
        magnitude = (
            entry.credit_amount
            if on_credit_side
            else entry.debit_amount
        )
        if magnitude > abs(diff) and magnitude > best_magnitude:
            best_magnitude = magnitude
            best_index = index

    if best_index is None:
        return

    target = entries[best_index]
    if target.credit_amount > 0:
        target.credit_amount -= abs(diff)
    else:
        target.debit_amount -= abs(diff)


__all__ = ["absorb_rounding_residual"]
