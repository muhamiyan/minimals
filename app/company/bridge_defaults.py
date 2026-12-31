"""Bridge account defaults — peta field company_config → akun preset COA Default.

Dipakai saat "Gunakan COA Default" diterapkan: field bridge yang masih
kosong diisi dengan akun preset (Barang Dagang). Field yang sudah diisi
manual tidak pernah ditimpa.
"""
from __future__ import annotations

# field company_config -> (account_code preset, expected account_type)
BRIDGE_DEFAULTS: dict[str, tuple[str, str]] = {
    "receivable_account_id": ("1130", "ASSET"),
    "payable_account_id": ("2110", "LIABILITY"),
    "output_tax_account_id": ("2120", "LIABILITY"),
    "input_tax_account_id": ("1160", "ASSET"),
    "default_inventory_account_id": ("1140", "ASSET"),
    "default_cogs_account_id": ("5110", "EXPENSE"),
    "default_sales_account_id": ("4110", "REVENUE"),
    "default_cash_account_id": ("1110", "ASSET"),
    "retained_earnings_account_id": ("3210", "EQUITY"),
}

__all__ = ["BRIDGE_DEFAULTS"]
