"""Template jurnal sistem untuk seed COA Balaka, ERPNext, dan ERPNext Indonesia.

Setiap baris template (kecuali Jurnal Manual) memetakan role akun ke kode akun
konkret pada seed COA pasangannya, sehingga transaksi baru langsung memiliki
akun default tanpa mapping manual. ``account_hint`` tetap dipertahankan untuk
dokumen operasional yang membutuhkan override akun dinamis.
"""
from __future__ import annotations

import logging
from collections.abc import Callable

from app.infra.audit import log as audit_log
from app.templates.models import JournalTemplate, JournalTemplateLine
from app.templates.repositories import TemplateRepository

_log = logging.getLogger(__name__)

LineSpec = tuple[int, str, str, str, str | None, str | None]
TemplateSpec = tuple[
    str, str, str, str, str, str, tuple[str, ...], tuple[LineSpec, ...]
]

CASHIER_TEMPLATE = "Penjualan Kasir"

# Role akun pada definisi template; nilai terakhir tiap line adalah role,
# bukan kode akun final.
_TEMPLATE_DEFS: tuple[TemplateSpec, ...] = (
    (
        "Setoran Modal",
        "RECEIPT",
        "FINANCING",
        "SIMPLE",
        "Setoran modal dari pemilik",
        "Setoran modal pemilik ke usaha",
        ("modal", "capital", "setoran", "investasi pemilik", "equity"),
        (
            (1, "DEBIT", "amount", "Penerimaan kas", None, "KAS"),
            (2, "CREDIT", "amount", "Modal pemilik", None, "MODAL"),
        ),
    ),
    (
        "Pembelian Persediaan",
        "EXPENSE",
        "OPERATING",
        "SIMPLE",
        "Template untuk mencatat pembelian persediaan/barang. Variabel: amount",
        "Template sistem untuk mencatat pembelian persediaan. Digunakan oleh fitur inventory management.",
        ("pembelian", "purchase", "persediaan", "inventory", "stock", "bahan"),
        (
            (1, "DEBIT", "amount", "Persediaan masuk", "PERSEDIAAN", "PERSEDIAAN"),
            (2, "CREDIT", "amount", "Pembayaran dari bank", "BANK", "BANK"),
        ),
    ),
    (
        "Penjualan Persediaan",
        "INCOME",
        "OPERATING",
        "DETAILED",
        "Template untuk mencatat penjualan persediaan dengan HPP. Variabel: cogsAmount revenueAmount",
        "Template sistem untuk mencatat penjualan dengan otomatis menghitung HPP.",
        ("penjualan", "sales", "persediaan", "inventory", "hpp", "cogs"),
        (
            (1, "DEBIT", "revenueAmount", "Penerimaan penjualan", "BANK", "BANK"),
            (2, "DEBIT", "cogsAmount", "Harga pokok penjualan", "HPP", "HPP"),
            (3, "CREDIT", "revenueAmount", "Pendapatan penjualan", "PENJUALAN", "PENJUALAN"),
            (4, "CREDIT", "cogsAmount", "Persediaan keluar", "PERSEDIAAN", "PERSEDIAAN"),
        ),
    ),
    (
        "Penyesuaian Persediaan Masuk",
        "EXPENSE",
        "OPERATING",
        "SIMPLE",
        "Stock opname lebih - persediaan bertambah",
        "Gunakan ketika stock opname menunjukkan persediaan fisik lebih banyak dari catatan.",
        ("stock opname", "penyesuaian", "adjustment", "persediaan lebih", "selisih"),
        (
            (1, "DEBIT", "amount", "Persediaan bertambah", "PERSEDIAAN", "PERSEDIAAN"),
            (2, "CREDIT", "amount", "Pendapatan lain-lain", None, "PENDAPATAN_LAIN"),
        ),
    ),
    (
        "Penyesuaian Persediaan Keluar",
        "EXPENSE",
        "OPERATING",
        "SIMPLE",
        "Stock opname kurang - persediaan berkurang (rusak/hilang)",
        "Gunakan ketika stock opname menunjukkan persediaan fisik kurang dari catatan.",
        ("stock opname", "penyesuaian", "adjustment", "persediaan kurang", "rusak", "expired", "waste"),
        (
            (1, "DEBIT", "amount", "Beban penyesuaian persediaan", None, "BEBAN_STOK"),
            (2, "CREDIT", "amount", "Persediaan berkurang", "PERSEDIAAN", "PERSEDIAAN"),
        ),
    ),
    (
        "Penyelesaian Produksi",
        "EXPENSE",
        "OPERATING",
        "DETAILED",
        "Konversi bahan baku menjadi barang jadi per komponen",
        "Pengakuan konversi bahan baku menjadi barang jadi saat production order selesai.",
        ("produksi", "production", "bom", "bahan baku", "barang jadi", "finished goods"),
        (
            (1, "DEBIT", "componentCost", "Persediaan barang jadi", "PERSEDIAAN_JADI", "PERSEDIAAN_JADI"),
            (2, "CREDIT", "componentCost", "Persediaan bahan baku", "PERSEDIAAN_BAHAN", "PERSEDIAAN_BAHAN"),
        ),
    ),
    (
        "Pengakuan Pendapatan Invoice",
        "INCOME",
        "OPERATING",
        "DETAILED",
        "Pengakuan pendapatan saat invoice dikirim. Variabel: revenueAmount ppnAmount arAmount",
        "Template sistem untuk pengakuan pendapatan invoice dan penjualan kasir.",
        ("invoice", "faktur", "pendapatan", "revenue", "piutang", "ppn"),
        (
            (1, "DEBIT", "arAmount", "Piutang usaha", "PIUTANG", "PIUTANG"),
            (2, "CREDIT", "revenueAmount", "Pendapatan usaha", "PENDAPATAN", "PENDAPATAN"),
            (3, "CREDIT", "ppnAmount", "PPN keluaran", "PPN_KELUARAN", "PPN_KELUARAN"),
        ),
    ),
    (
        "Tagihan Vendor",
        "EXPENSE",
        "OPERATING",
        "DETAILED",
        "Pengakuan beban saat tagihan vendor disetujui. Variabel: expenseAmount ppnAmount apAmount",
        "Template sistem untuk pengakuan beban tagihan vendor.",
        ("bill", "tagihan", "vendor", "expense", "hutang", "ppn masukan"),
        (
            (1, "DEBIT", "expenseAmount", "Beban usaha", "BEBAN", "BEBAN"),
            (2, "DEBIT", "ppnAmount", "PPN masukan", "PPN_MASUKAN", "PPN_MASUKAN"),
            (3, "CREDIT", "apAmount", "Hutang usaha", "HUTANG", "HUTANG"),
        ),
    ),
    (
        "Penerimaan Piutang",
        "INCOME",
        "OPERATING",
        "SIMPLE",
        "Penerimaan pelunasan piutang klien. Variabel: amount",
        "Template sistem untuk pelunasan piutang. Digunakan oleh fitur invoices.",
        ("penerimaan", "pelunasan", "piutang", "receivable", "ar", "collection"),
        (
            (1, "DEBIT", "amount", "Kas/Bank", "BANK", "BANK"),
            (2, "CREDIT", "amount", "Piutang usaha", "PIUTANG", "PIUTANG"),
        ),
    ),
    (
        "Pembayaran Hutang",
        "EXPENSE",
        "OPERATING",
        "SIMPLE",
        "Pembayaran pelunasan hutang vendor. Variabel: amount",
        "Template sistem untuk pelunasan hutang. Digunakan oleh fitur bills.",
        ("pembayaran", "pelunasan", "hutang", "payable", "ap", "payment"),
        (
            (1, "DEBIT", "amount", "Hutang usaha", "HUTANG", "HUTANG"),
            (2, "CREDIT", "amount", "Kas/Bank", "BANK", "BANK"),
        ),
    ),
    (
        CASHIER_TEMPLATE,
        "INCOME",
        "OPERATING",
        "DETAILED",
        "Pengakuan pendapatan kasir tunai/QRIS. Variabel: amount revenueAmount",
        "Template sistem untuk penjualan kasir tanpa stok: Dr Kas, Cr Pendapatan.",
        ("kasir", "cashier", "penjualan tunai", "qris", "pendapatan"),
        (
            (1, "DEBIT", "amount", "Penerimaan kas/Bank", "BANK", "BANK"),
            (2, "CREDIT", "revenueAmount", "Pendapatan penjualan", "PENDAPATAN", "PENDAPATAN"),
        ),
    ),
    (
        "Jurnal Manual",
        "TRANSFER",
        "OPERATING",
        "SIMPLE",
        "Template untuk jurnal manual. Pilih akun debit dan kredit saat membuat transaksi",
        "Template untuk membuat jurnal manual dimana user memilih sendiri akun debit dan kredit.",
        ("jurnal manual", "manual journal", "koreksi", "adjustment", "penyesuaian"),
        (
            (1, "DEBIT", "amount", "Akun yang didebit", None, None),
            (2, "CREDIT", "amount", "Akun yang dikredit", None, None),
        ),
    ),
    (
        "Bayar Sewa",
        "EXPENSE",
        "OPERATING",
        "SIMPLE",
        "Pembayaran sewa tempat usaha",
        "Gunakan template ini untuk mencatat pembayaran sewa tempat usaha.",
        ("sewa", "rent", "tempat", "ruko", "kios", "booth"),
        (
            (1, "DEBIT", "amount", "Beban sewa", None, "BEBAN_SEWA"),
            (2, "CREDIT", "amount", "Pembayaran kas", None, "KAS"),
        ),
    ),
    (
        "Bayar Listrik",
        "EXPENSE",
        "OPERATING",
        "SIMPLE",
        "Pembayaran listrik bulanan",
        "Gunakan template ini untuk mencatat pembayaran tagihan listrik bulanan.",
        ("listrik", "electricity", "pln", "token", "utility"),
        (
            (1, "DEBIT", "amount", "Beban listrik", None, "BEBAN_LISTRIK"),
            (2, "CREDIT", "amount", "Pembayaran kas", None, "KAS"),
        ),
    ),
)

# Role -> kode akun pada masing-masing seed COA.
BALAKA_ACCOUNT_CODES: dict[str, str] = {
    "KAS": "1110",
    "BANK": "1120",
    "MODAL": "3110",
    "PERSEDIAAN": "1140",
    "PERSEDIAAN_JADI": "1150",
    "PERSEDIAAN_BAHAN": "1140",
    "HPP": "5110",
    "PENJUALAN": "4110",
    "PENDAPATAN": "4110",
    "PENDAPATAN_LAIN": "7120",
    "PIUTANG": "1130",
    "PPN_KELUARAN": "2120",
    "PPN_MASUKAN": "1160",
    "BEBAN": "6140",
    "BEBAN_STOK": "8130",
    "HUTANG": "2110",
    "BEBAN_SEWA": "6110",
    "BEBAN_LISTRIK": "6120",
}

ERPNEXT_ACCOUNT_CODES: dict[str, str] = {
    "KAS": "1110",
    "BANK": "1110",
    "MODAL": "3100",
    "PERSEDIAAN": "1410",
    "PERSEDIAAN_JADI": "1410",
    "PERSEDIAAN_BAHAN": "1410",
    "HPP": "5111",
    "PENJUALAN": "4110",
    "PENDAPATAN": "4110",
    "PENDAPATAN_LAIN": "4230",
    "PIUTANG": "1310",
    "PPN_KELUARAN": "2310",
    "PPN_MASUKAN": "1660",
    "BEBAN": "5223",
    "BEBAN_STOK": "5119",
    "HUTANG": "2110",
    "BEBAN_SEWA": "5209",
    "BEBAN_LISTRIK": "5217",
}

ERPNEXT_INDONESIA_ACCOUNT_CODES: dict[str, str] = {
    "KAS": "1111.002",
    "BANK": "1111.002",
    "MODAL": "3110.000",
    "PERSEDIAAN": "1141.000",
    "PERSEDIAAN_JADI": "1141.000",
    "PERSEDIAAN_BAHAN": "1141.000",
    "HPP": "4210.000",
    "PENJUALAN": "4110.000",
    "PENDAPATAN": "4110.000",
    "PENDAPATAN_LAIN": "4480.000",
    "PIUTANG": "1131.0010",
    "PPN_KELUARAN": "2142.000",
    "PPN_MASUKAN": "1152.001",
    "BEBAN": "5130.012",
    "BEBAN_STOK": "5110.020",
    "HUTANG": "2111.001",
    "BEBAN_SEWA": "5130.013",
    "BEBAN_LISTRIK": "5130.001",
}


def _resolve_templates(
    codes: dict[str, str],
    *,
    prefix: str = "",
) -> tuple[TemplateSpec, ...]:
    resolved: list[TemplateSpec] = []
    for (
        name,
        category,
        cash_flow,
        template_type,
        description,
        semantic,
        keywords,
        lines,
    ) in _TEMPLATE_DEFS:
        resolved_lines: list[LineSpec] = []
        for order, position, formula, line_description, hint, role in lines:
            account_code = codes.get(role) if role is not None else None
            if role is not None and account_code is None:
                raise ValueError(f"missing account code for role {role}")
            resolved_lines.append(
                (
                    order,
                    position,
                    formula,
                    line_description,
                    hint,
                    account_code,
                )
            )
        resolved.append(
            (
                f"{prefix}{name}",
                category,
                cash_flow,
                template_type,
                description,
                semantic,
                keywords,
                tuple(resolved_lines),
            )
        )
    return tuple(resolved)


DEFAULT_TEMPLATES: tuple[TemplateSpec, ...] = _resolve_templates(
    BALAKA_ACCOUNT_CODES
)
ERPNEXT_TEMPLATES: tuple[TemplateSpec, ...] = _resolve_templates(
    ERPNEXT_ACCOUNT_CODES,
    prefix="ERPNext Standard - ",
)
ERPNEXT_INDONESIA_TEMPLATES: tuple[TemplateSpec, ...] = _resolve_templates(
    ERPNEXT_INDONESIA_ACCOUNT_CODES,
    prefix="ERPNext Indonesia - ",
)

TEMPLATE_SEEDS: dict[str, tuple[TemplateSpec, ...]] = {
    "default-templates": DEFAULT_TEMPLATES,
    "erpnext-templates": ERPNEXT_TEMPLATES,
    "erpnext-id-templates": ERPNEXT_INDONESIA_TEMPLATES,
}


def _account_id_for(
    accounts,
    code: str | None,
):
    if code is None:
        return None
    account = accounts.find_by_code(code)
    if account is None:
        return None
    if not account.active or account.is_header:
        return None
    return account.id


def install_default_templates(
    *,
    accounts,
    templates: TemplateRepository,
    flush: Callable[[], None],
    actor_id: str | None = None,
    seed_key: str = "default-templates",
) -> dict[str, int]:
    """Pasang template sistem seed terpilih; yang sudah ada dilewati.

    Template sistem yang sudah ada tetapi barisnya masih belum punya
    ``account_id`` akan direkonsiliasi dengan akun seed saat ini, sehingga
    pemasangan ulang setelah COA tersedia mengisi default akun yang hilang.
    """
    seed = TEMPLATE_SEEDS[seed_key]
    created = 0
    skipped = 0
    for (
        name,
        category,
        cash_flow,
        template_type,
        description,
        semantic,
        keywords,
        lines,
    ) in seed:
        existing = templates.find_by_name(name)
        if existing is not None:
            if not existing.is_system:
                _log.warning(
                    "system journal template %s skipped: non-system "
                    "template with the same name exists",
                    name,
                )
            else:
                existing_lines = {
                    line.line_order: line for line in existing.lines
                }
                reconciled = False
                for order, _position, _formula, _desc, _hint, code in lines:
                    line = existing_lines.get(order)
                    if line is None or line.account_id is not None:
                        continue
                    account_id = _account_id_for(accounts, code)
                    if account_id is not None:
                        line.account_id = account_id
                        reconciled = True
                if reconciled:
                    flush()
            skipped += 1
            continue
        template = JournalTemplate(
            name=name,
            category=category,
            cash_flow_category=cash_flow,
            template_type=template_type,
            description=description,
            semantic_description=semantic,
            keywords=list(keywords),
            is_system=True,
            active=True,
            version=1,
        )
        for order, position, formula, line_description, hint, code in lines:
            template.lines.append(
                JournalTemplateLine(
                    line_order=order,
                    position=position,
                    formula=formula,
                    description=line_description,
                    account_id=_account_id_for(accounts, code),
                    account_hint=hint,
                )
            )
        templates.add(template)
        flush()
        created += 1
    if created and actor_id is not None:
        audit_log(
            "journal_templates_default_installed",
            user_id=actor_id,
            resource="templates",
            details={"created": created, "skipped": skipped},
        )
    return {"templatesCreated": created, "templatesSkipped": skipped}


__all__ = [
    "BALAKA_ACCOUNT_CODES",
    "CASHIER_TEMPLATE",
    "DEFAULT_TEMPLATES",
    "ERPNEXT_ACCOUNT_CODES",
    "ERPNEXT_INDONESIA_ACCOUNT_CODES",
    "ERPNEXT_INDONESIA_TEMPLATES",
    "ERPNEXT_TEMPLATES",
    "TEMPLATE_SEEDS",
    "install_default_templates",
]
