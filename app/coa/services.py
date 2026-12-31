"""COA domain service — business logic + transaction boundary."""
from __future__ import annotations

from decimal import Decimal

from app.coa.defaults import DEFAULT_COA, HEADER_CODES
from app.coa.dto import AccountCreateIn, AccountUpdateIn
from app.coa.models import ChartOfAccount
from app.coa.numbering import next_child_account_code
from app.coa.repositories import CoaRepository
from app.company.bridge_defaults import BRIDGE_DEFAULTS
from app.company.models import CompanyConfig
from app.company.repositories import CompanyRepository
from app.infra.audit import log as audit_log
from app.templates.defaults import install_default_templates
from app.templates.repositories import (
    TemplateLineRepository,
    TemplateRepository,
)
from app.transactions.repositories import (
    JournalEntryRepository,
    TransactionAccountMappingRepository,
)
from framework.base.service import ServiceBase
from framework.exceptions import Conflict, NotFound


class CoaService(ServiceBase[CoaRepository]):
    repository_class = CoaRepository

    def __init__(
        self,
        repo: CoaRepository | None = None,
        template_lines: TemplateLineRepository | None = None,
        entries: JournalEntryRepository | None = None,
        mappings: TransactionAccountMappingRepository
        | None = None,
        company: CompanyRepository | None = None,
        templates: TemplateRepository | None = None,
    ):
        super().__init__(repo)
        self._template_lines = template_lines or TemplateLineRepository()
        self._entries = entries or JournalEntryRepository()
        self._mappings = (
            mappings or TransactionAccountMappingRepository()
        )
        self._company = company or CompanyRepository()
        self._templates = templates or TemplateRepository()

    def list_accounts(
        self, *, search: str | None = None, page: int = 1, per_page: int = 20
    ) -> tuple[list[ChartOfAccount], int]:
        return self._repo.list_accounts(search=search, page=page, per_page=per_page)

    def get_tree(self) -> list[ChartOfAccount]:
        accounts = self._repo.list(order_by=ChartOfAccount.account_code)
        by_id: dict[str, ChartOfAccount] = {}
        for account in accounts:
            account._children = []
            by_id[account.id] = account
        roots: list[ChartOfAccount] = []
        for account in accounts:
            parent = by_id.get(account.parent_id) if account.parent_id else None
            if parent is not None:
                parent._children.append(account)
            else:
                roots.append(account)

        raw = self._repo.entry_sums_by_account()
        signed: dict[str, Decimal] = {}

        def walk(node: ChartOfAccount) -> Decimal:
            total = raw.get(node.id, Decimal("0"))
            for child in node._children:
                total += walk(child)
            signed[node.id] = total
            return total

        for root in roots:
            walk(root)

        def fmt(node: ChartOfAccount) -> None:
            value = signed.get(node.id, Decimal("0"))
            if node.normal_balance != "DEBIT":
                value = -value
            if value == 0:
                value = Decimal("0")
            node.balance = format(value, ".2f")
            for child in node._children:
                fmt(child)

        for root in roots:
            fmt(root)
        return roots

    def get_account(self, account_id: str) -> ChartOfAccount:
        account = self._repo.get(account_id)
        if account is None:
            raise NotFound("account_not_found")
        return account

    def next_child_code(self, parent_id: str) -> str:
        parent = self._repo.get(parent_id)
        if parent is None:
            raise NotFound("parent_account_not_found")
        return next_child_account_code(
            parent.account_code,
            sibling_codes=self._repo.child_codes(parent.id),
            existing_codes=self._repo.all_codes(),
        )

    def create(self, dto: AccountCreateIn, *, actor_id: str) -> ChartOfAccount:
        if self._repo.find_by_code(dto.account_code) is not None:
            raise Conflict("account_code_taken")

        parent = None
        if dto.parent_id is not None:
            parent = self._repo.get(dto.parent_id)
            if parent is None:
                raise NotFound("parent_account_not_found")

        account = ChartOfAccount(
            account_code=dto.account_code,
            name=dto.name,
            account_type=dto.account_type,
            normal_balance=dto.normal_balance,
            parent_id=dto.parent_id,
            level=(parent.level + 1) if parent is not None else 1,
            is_header=dto.is_header,
            is_permanent=dto.is_permanent,
            active=dto.active,
        )
        self._repo.add(account)
        self._flush()
        audit_log(
            "account_created",
            user_id=actor_id,
            resource=f"accounts/{account.id}",
            details={"account_code": account.account_code},
        )
        self._commit()
        return account

    def can_apply_default(self) -> dict:
        """Status bootstrap COA default: bisa diterapkan & sudah terpasang."""
        codes = {row[0] for row in DEFAULT_COA}
        return {
            "canApply": not self._repo.has_journal_activity(),
            "applied": codes.issubset(self._repo.all_codes()),
        }

    def apply_default(self, *, actor_id: str) -> dict:
        """Terapkan preset "COA Default Indonesia".

        Kode akun yang sudah ada dilewati (tidak di-overwrite); akun baru
        dibuat dengan parent lintas-referensi preset. Template jurnal sistem
        juga dipasang bila belum ada. Ditolak kalau buku sudah terpakai —
        COA Default hanya untuk bootstrap.
        """
        if self._repo.has_journal_activity():
            raise Conflict("coa_in_use")
        by_code: dict[str, ChartOfAccount] = {}
        created = 0
        skipped = 0
        for code, name, account_type, parent_code, normal_balance, is_permanent in DEFAULT_COA:
            existing = self._repo.find_by_code(code)
            if existing is not None:
                skipped += 1
                by_code[code] = existing
                continue

            parent = by_code.get(parent_code) if parent_code else None
            account = ChartOfAccount(
                account_code=code,
                name=name,
                account_type=account_type,
                normal_balance=normal_balance,
                parent_id=parent.id if parent else None,
                level=(parent.level + 1) if parent else 1,
                is_header=code in HEADER_CODES,
                is_permanent=is_permanent,
                active=True,
            )
            self._repo.add(account)
            self._flush()
            by_code[code] = account
            created += 1

        bridges_filled = self._fill_bridge_accounts(by_code)
        template_result = install_default_templates(
            accounts=self._repo,
            templates=self._templates,
            flush=self._flush,
            actor_id=actor_id,
        )
        audit_log(
            "coa_default_applied",
            user_id=actor_id,
            resource="coa",
            details={
                "created": created,
                "skipped": skipped,
                "bridgesFilled": bridges_filled,
                **template_result,
            },
        )
        self._commit()
        return {
            "created": created,
            "skipped": skipped,
            "bridgesFilled": bridges_filled,
            **template_result,
        }

    def _fill_bridge_accounts(
        self, by_code: dict[str, ChartOfAccount]
    ) -> int:
        """Isi bridge account company_config yang masih kosong dari preset.

        Nilai yang sudah diisi manual tidak pernah ditimpa; akun yang
        salah tipe / header dilewati (field tetap kosong). Row singleton
        dibuat bila belum ada supaya fresh install langsung terisi.
        """
        config = self._company.find_singleton()
        if config is None:
            config = CompanyConfig()
            self._company.add(config)

        filled = 0
        for field_name, (code, account_type) in BRIDGE_DEFAULTS.items():
            if getattr(config, field_name):
                continue
            account = by_code.get(code)
            if account is None:
                continue
            if account.is_header or account.account_type != account_type:
                continue
            if not account.active:
                continue
            setattr(config, field_name, account.id)
            filled += 1
        if filled:
            self._flush()
        return filled

    def update(
        self, account_id: str, dto: AccountUpdateIn, *, actor_id: str
    ) -> ChartOfAccount:
        account = self.get_account(account_id)

        data = dto.model_dump(by_alias=False, exclude_unset=True)
        structure_changed = any(
            key in data and data[key] != getattr(account, key)
            for key in ("account_type", "normal_balance", "is_header")
        )
        if structure_changed and (
            self._entries.count_for_account(account.id) > 0
            or self._repo.count_children(account.id) > 0
            or self._account_is_referenced(account.id)
        ):
            raise Conflict("account_in_use")
        if data.get("active") is False and (
            self._account_is_referenced(account.id)
            or self._template_lines.find(account_id=account.id)
            or self._mappings.count_for_account(account.id) > 0
        ):
            raise Conflict("account_in_use")
        if "account_code" in data:
            existing = self._repo.find_by_code(data["account_code"])
            if existing is not None and existing.id != account.id:
                raise Conflict("account_code_taken")

        if "parent_id" in data:
            new_parent_id = data["parent_id"]
            if new_parent_id is not None:
                parent = self._repo.get(new_parent_id)
                if parent is None:
                    raise NotFound("parent_account_not_found")
                if parent.id == account.id:
                    raise Conflict("account_cannot_be_own_parent")
                self._ensure_no_cycle(account, parent)
                data["level"] = parent.level + 1
            else:
                data["level"] = 1

        for key, value in data.items():
            if value is None and key != "parent_id":
                continue
            setattr(account, key, value)

        self._repo.recompute_levels(account)
        self._flush()
        audit_log(
            "account_updated",
            user_id=actor_id,
            resource=f"accounts/{account.id}",
            details={"changed": sorted(data.keys())},
        )
        self._commit()
        return account

    def _account_is_referenced(self, account_id: str) -> bool:
        """Akun dipakai sebagai link di tabel lain (SET NULL FK)."""
        return self._repo.is_referenced(account_id)

    def _ensure_no_cycle(
        self, account: ChartOfAccount, parent: ChartOfAccount
    ) -> None:
        current = parent
        visited: set[str] = set()
        while current is not None:
            if current.id == account.id:
                raise Conflict("account_cycle_detected")
            if current.id in visited:
                break
            visited.add(current.id)
            current = (
                self._repo.get(current.parent_id)
                if current.parent_id is not None
                else None
            )

    def delete(self, account_id: str, *, actor_id: str) -> ChartOfAccount:
        account = self.get_account(account_id)
        if self._repo.count_children(account_id) > 0:
            raise Conflict("account_has_children")
        if self._template_lines.find(account_id=account_id):
            raise Conflict("account_used_by_template")
        if self._account_is_referenced(account_id):
            # Bridge account (company config), link GL produk,
            # rekening bank, atau akun beban bill — FK-nya
            # SET NULL/NO ACTION, hapus akan memutus link
            # atau meninggalkan referensi gantung.
            raise Conflict("account_used_in_reference")
        if self._entries.count_for_account(account_id) > 0:
            raise Conflict("account_used_in_journal")
        if self._mappings.count_for_account(account_id) > 0:
            raise Conflict("account_used_in_mapping")

        self._repo.delete(account)
        audit_log(
            "account_deleted",
            user_id=actor_id,
            resource=f"accounts/{account.id}",
            details={"account_code": account.account_code},
        )
        self._commit()
        return account


__all__ = ["CoaService"]
