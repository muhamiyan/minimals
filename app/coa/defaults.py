"""Preset "COA Default Indonesia" — bagan akun bawaan untuk UKM.

Statis di kode (tanpa migrasi). Dipakai ``CoaService.apply_default`` dan
beranda ``/accounts`` (tombol "Gunakan COA Default").

Penomoran mengikuti format ERPNext (4 digit hierarkis: 1000 → 1100 → 1110).
Struktur: flat list yang parent selalu hadir sebelum anaknya. ``is_header``
dan ``level`` dihitung dari rantai parent saat apply; ``is_permanent`` ikut
data bawaan (yang "berjalan" — pendapatan & beban — tidak permanen).
"""
from __future__ import annotations

# (account_code, name, account_type, parent_code, normal_balance, is_permanent)
DEFAULT_COA: tuple[tuple[str, str, str, str | None, str, bool], ...] = (
    ("1000", "ASET", "ASSET", None, "DEBIT", True),
    ("1100", "Aset Lancar", "ASSET", "1000", "DEBIT", True),
    ("1110", "Kas", "ASSET", "1100", "DEBIT", True),
    ("1120", "Bank BCA", "ASSET", "1100", "DEBIT", True),
    ("1130", "Piutang Usaha", "ASSET", "1100", "DEBIT", True),
    ("1140", "Persediaan Barang Dagang", "ASSET", "1100", "DEBIT", True),
    ("1150", "Persediaan Barang Jadi", "ASSET", "1100", "DEBIT", True),
    ("1160", "PPN Masukan", "ASSET", "1100", "DEBIT", True),
    ("1200", "Aset Tetap", "ASSET", "1000", "DEBIT", True),
    ("1210", "Peralatan Toko", "ASSET", "1200", "DEBIT", True),
    ("1220", "Akum. Penyusutan Peralatan", "ASSET", "1200", "CREDIT", True),
    ("2000", "LIABILITAS", "LIABILITY", None, "CREDIT", True),
    ("2100", "Liabilitas Jangka Pendek", "LIABILITY", "2000", "CREDIT", True),
    ("2110", "Hutang Usaha", "LIABILITY", "2100", "CREDIT", True),
    ("2120", "Hutang PPN", "LIABILITY", "2100", "CREDIT", True),
    ("3000", "EKUITAS", "EQUITY", None, "CREDIT", True),
    ("3100", "Modal", "EQUITY", "3000", "CREDIT", True),
    ("3110", "Modal Pemilik", "EQUITY", "3100", "CREDIT", True),
    ("3200", "Laba Ditahan", "EQUITY", "3000", "CREDIT", True),
    ("3210", "Laba Tahun Berjalan", "EQUITY", "3200", "CREDIT", True),
    ("4000", "PENDAPATAN", "REVENUE", None, "CREDIT", False),
    ("4100", "Pendapatan Usaha", "REVENUE", "4000", "CREDIT", False),
    ("4110", "Penjualan Barang Dagang", "REVENUE", "4100", "CREDIT", False),
    ("4120", "Penjualan Barang Jadi", "REVENUE", "4100", "CREDIT", False),
    ("5000", "HARGA POKOK PENJUALAN", "EXPENSE", None, "DEBIT", False),
    ("5100", "HPP Barang Dagang", "EXPENSE", "5000", "DEBIT", False),
    ("5110", "HPP Barang Dagang", "EXPENSE", "5100", "DEBIT", False),
    ("5200", "HPP Barang Jadi", "EXPENSE", "5000", "DEBIT", False),
    ("5210", "HPP Barang Jadi", "EXPENSE", "5200", "DEBIT", False),
    ("6000", "BEBAN OPERASIONAL", "EXPENSE", None, "DEBIT", False),
    ("6100", "Beban Operasional Lainnya", "EXPENSE", "6000", "DEBIT", False),
    ("6110", "Beban Sewa", "EXPENSE", "6100", "DEBIT", False),
    ("6120", "Beban Listrik", "EXPENSE", "6100", "DEBIT", False),
    ("6130", "Beban Administrasi Bank", "EXPENSE", "6100", "DEBIT", False),
    ("6140", "Beban Operasional Lainnya", "EXPENSE", "6100", "DEBIT", False),
    ("7000", "PENDAPATAN LAIN-LAIN", "REVENUE", None, "CREDIT", False),
    ("7100", "Pendapatan Lain-lain", "REVENUE", "7000", "CREDIT", False),
    ("7110", "Pendapatan Bunga", "REVENUE", "7100", "CREDIT", False),
    ("7120", "Pendapatan Lain-lain", "REVENUE", "7100", "CREDIT", False),
    ("8000", "BEBAN LAIN-LAIN", "EXPENSE", None, "DEBIT", False),
    ("8100", "Beban Lain-lain", "EXPENSE", "8000", "DEBIT", False),
    ("8110", "Beban Bunga", "EXPENSE", "8100", "DEBIT", False),
    ("8120", "Beban Denda", "EXPENSE", "8100", "DEBIT", False),
    ("8130", "Beban Lain-lain", "EXPENSE", "8100", "DEBIT", False),
)

# Kode yang punya anak di preset (dipakai untuk is_header).
HEADER_CODES = frozenset(parent for _, _, _, parent, _, _ in DEFAULT_COA if parent)

__all__ = ["DEFAULT_COA", "HEADER_CODES"]
