"""Validasi link akun GL lintas domain.

Akun yang bisa dipakai sebagai link posting harus:
bukan header (grup tidak bisa di-post), dan — untuk
link bertipe — cocok dengan tipe akun tujuannya
(persediaan = ASSET, HPP = EXPENSE, penjualan =
REVENUE, piutang = ASSET, hutang = LIABILITY).
Dicek di sini supaya semua domain memakai aturan
yang sama; akun yang salah tipe baru gagal saat
jurnal di-post tanpa validasi ini.
"""
from __future__ import annotations

from app.coa.models import ChartOfAccount
from framework.exceptions import InvalidOperation, NotFound


def assert_linkable(
    account: ChartOfAccount | None,
    *,
    account_type: str | None = None,
) -> ChartOfAccount:
    """Return ``account`` kalau layak dipakai sebagai link.

    Raise:
        NotFound: akun tidak ada.
        InvalidOperation: akun header atau salah tipe.
    """
    if account is None:
        raise NotFound("account_not_found")
    if account.is_header:
        raise InvalidOperation("account_not_postable")
    if not account.active:
        raise InvalidOperation("account_inactive")
    if account_type is not None and account.account_type != account_type:
        raise InvalidOperation("account_type_mismatch")
    return account


__all__ = ["assert_linkable"]
