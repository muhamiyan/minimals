"""Bulk import service for the Import Wizard.

Cross-domain orchestration over COA and Journal Templates. Each row
(or template document) imports in its own service call, so one bad row
never rolls back rows that already succeeded.
"""
from __future__ import annotations

from typing import Any

from app.coa.defaults import DEFAULT_COA, HEADER_CODES
from app.coa.dto import AccountCreateIn
from app.coa.erpnext_defaults import ERPNEXT_COA, ERPNEXT_INDONESIA_COA
from app.coa.repositories import CoaRepository
from app.coa.services import CoaService
from app.templates.defaults import TEMPLATE_SEEDS
from app.templates.dto import TemplateCreateIn
from app.templates.services import TemplateService
from framework.exceptions import DomainException, NotFound, ValidationFailed
from framework.extensions import db

MAX_IMPORT_ROWS = 5000


def _text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _optional_text(value: Any) -> str | None:
    text = _text(value)
    return text or None


def _bool(value: Any, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    text = _text(value).lower()
    if text == "":
        return default
    if text in ("1", "true", "yes", "y", "ya"):
        return True
    if text in ("0", "false", "no", "n", "tidak"):
        return False
    raise ValidationFailed("invalid_boolean_value")


def _row_label(row: Any, index: int, *keys: str) -> str:
    if isinstance(row, dict):
        for key in keys:
            value = _text(row.get(key))
            if value:
                return value
    return f"Row {index + 1}"


def _validate_rows(rows: Any) -> list[dict[str, Any]]:
    if not isinstance(rows, list):
        raise ValidationFailed("rows_required")
    if len(rows) > MAX_IMPORT_ROWS:
        raise ValidationFailed("too_many_rows")
    return [row if isinstance(row, dict) else {} for row in rows]


class ImportService:
    def __init__(
        self,
        accounts: CoaRepository | None = None,
    ):
        self._accounts = accounts or CoaRepository()

    # ------------------------------------------------------------------
    # Presets
    # ------------------------------------------------------------------
    def preset(self, key: str) -> dict[str, Any]:
        if key == "default-coa":
            return {
                "type": "accounts",
                "rows": self._default_coa_rows(),
            }
        if key == "erpnext-coa":
            return {
                "type": "accounts",
                "rows": self._erpnext_coa_rows(ERPNEXT_COA),
            }
        if key == "erpnext-id-coa":
            return {
                "type": "accounts",
                "rows": self._erpnext_coa_rows(ERPNEXT_INDONESIA_COA),
            }
        if key in TEMPLATE_SEEDS:
            return {
                "type": "templates",
                "rows": self._template_rows(key),
            }
        raise NotFound("import_preset_not_found")

    def _default_coa_rows(self) -> list[dict[str, Any]]:
        return [
            {
                "accountCode": code,
                "name": name,
                "accountType": account_type,
                "parentCode": parent_code or "",
                "normalBalance": normal_balance,
                "isHeader": code in HEADER_CODES,
                "isPermanent": is_permanent,
                "active": True,
            }
            for (
                code,
                name,
                account_type,
                parent_code,
                normal_balance,
                is_permanent,
            ) in DEFAULT_COA
        ]

    def _erpnext_coa_rows(
        self,
        seed: tuple[
            tuple[str, str, str, str | None, str, bool, bool],
            ...,
        ],
    ) -> list[dict[str, Any]]:
        return [
            {
                "accountCode": code,
                "name": name,
                "accountType": account_type,
                "parentCode": parent_code or "",
                "normalBalance": normal_balance,
                "isHeader": is_header,
                "isPermanent": is_permanent,
                "active": True,
            }
            for (
                code,
                name,
                account_type,
                parent_code,
                normal_balance,
                is_permanent,
                is_header,
            ) in seed
        ]

    def _template_rows(self, seed_key: str) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for (
            name,
            category,
            cash_flow,
            template_type,
            description,
            _semantic,
            _keywords,
            lines,
        ) in TEMPLATE_SEEDS[seed_key]:
            for order, position, formula, line_description, hint, code in lines:
                rows.append(
                    {
                        "name": name,
                        "category": category,
                        "cashFlowCategory": cash_flow or "",
                        "templateType": template_type,
                        "description": description or "",
                        "lineOrder": order,
                        "position": position,
                        "formula": formula,
                        "lineDescription": line_description or "",
                        "accountCode": code or "",
                        "accountHint": hint or "",
                    }
                )
        return rows

    # ------------------------------------------------------------------
    # Chart of Accounts
    # ------------------------------------------------------------------
    def import_accounts(
        self, rows: Any, *, actor_id: str
    ) -> dict[str, Any]:
        row_list = _validate_rows(rows)
        service = CoaService()
        success_by_index: dict[int, str] = {}
        failed_by_index: dict[int, dict[str, Any]] = {}
        processed: set[int] = set()
        in_progress: set[int] = set()
        row_by_code: dict[str, int] = {}
        for index, row in enumerate(row_list):
            code = _text(row.get("accountCode"))
            if code and code not in row_by_code:
                row_by_code[code] = index

        def import_account(index: int) -> None:
            if index in processed:
                return
            if index in in_progress:
                raise ValidationFailed("account_cycle_detected")
            row = row_list[index]
            label = _row_label(row, index, "accountCode", "name")
            in_progress.add(index)
            try:
                payload = {
                    "accountCode": _text(row.get("accountCode")),
                    "name": _text(row.get("name")),
                    "accountType": _text(row.get("accountType")),
                    "normalBalance": _text(row.get("normalBalance")),
                    "isHeader": _bool(row.get("isHeader"), False),
                    "isPermanent": _bool(
                        row.get("isPermanent"), False
                    ),
                    "active": _bool(row.get("active"), True),
                }
                parent_code = _text(row.get("parentCode"))
                if parent_code:
                    parent = self._accounts.find_by_code(parent_code)
                    if parent is None:
                        parent_index = row_by_code.get(parent_code)
                        if parent_index is None:
                            raise ValidationFailed(
                                "parent_account_not_found"
                            )
                        import_account(parent_index)
                        parent = self._accounts.find_by_code(
                            parent_code
                        )
                        if parent is None:
                            raise ValidationFailed(
                                "parent_account_not_found"
                            )
                    payload["parentId"] = parent.id
                dto = AccountCreateIn.validate(payload)
                account = service.create(dto, actor_id=actor_id)
                success_by_index[index] = (
                    f"{account.account_code} — {account.name}"
                )
            except DomainException as exc:
                db.session.rollback()
                failed_by_index[index] = {
                    "name": label,
                    "message": exc.message,
                    "rows": [index],
                }
            finally:
                in_progress.discard(index)
                processed.add(index)

        for index in range(len(row_list)):
            import_account(index)
        return {
            "success": [
                success_by_index[index]
                for index in sorted(success_by_index)
            ],
            "failed": [
                failed_by_index[index]
                for index in sorted(failed_by_index)
            ],
            "skipped": [],
        }

    # ------------------------------------------------------------------
    # Journal Templates
    # ------------------------------------------------------------------
    def import_templates(
        self, rows: Any, *, actor_id: str
    ) -> dict[str, Any]:
        row_list = _validate_rows(rows)
        groups = self._group_template_rows(row_list)
        service = TemplateService()
        success: list[str] = []
        failed: list[dict[str, Any]] = []
        for group in groups:
            indices = [index for index, _row in group["rows"]]
            label = group["name"] or f"Row {indices[0] + 1}"
            try:
                if not group["name"]:
                    raise ValidationFailed("template_name_required")
                payload = self._template_payload(group)
                dto = TemplateCreateIn.validate(payload)
                template = service.create(dto, actor_id=actor_id)
                success.append(template.name)
            except DomainException as exc:
                db.session.rollback()
                failed.append(
                    {
                        "name": label,
                        "message": exc.message,
                        "rows": indices,
                    }
                )
        return {
            "success": success,
            "failed": failed,
            "skipped": [],
        }

    def _group_template_rows(
        self, rows: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        groups: list[dict[str, Any]] = []
        by_name: dict[str, dict[str, Any]] = {}
        current: dict[str, Any] | None = None
        for index, row in enumerate(rows):
            name = _text(row.get("name"))
            if name:
                group = by_name.get(name)
                if group is None:
                    group = {"name": name, "rows": []}
                    by_name[name] = group
                    groups.append(group)
                group["rows"].append((index, row))
                current = group
            elif current is not None:
                current["rows"].append((index, row))
            else:
                groups.append(
                    {"name": "", "rows": [(index, row)]}
                )
        return groups

    def _template_payload(
        self, group: dict[str, Any]
    ) -> dict[str, Any]:
        header = group["rows"][0][1]
        lines: list[dict[str, Any]] = []
        for index, row in group["rows"]:
            line: dict[str, Any] = {
                "lineOrder": _text(row.get("lineOrder")),
                "position": _text(row.get("position")),
                "formula": _text(row.get("formula")) or "amount",
            }
            description = _optional_text(row.get("lineDescription"))
            if description:
                line["description"] = description
            hint = _optional_text(row.get("accountHint"))
            if hint:
                line["accountHint"] = hint
            account_code = _text(row.get("accountCode"))
            if account_code:
                account = self._accounts.find_by_code(account_code)
                if account is None:
                    raise ValidationFailed(
                        f"account_not_found_row_{index + 1}"
                    )
                line["accountId"] = account.id
            lines.append(line)
        return {
            "name": group["name"],
            "category": _text(header.get("category")),
            "cashFlowCategory": _optional_text(
                header.get("cashFlowCategory")
            ),
            "templateType": _text(header.get("templateType"))
            or "SIMPLE",
            "description": _optional_text(header.get("description")),
            "active": _bool(header.get("active"), True),
            "lines": lines,
        }


__all__ = ["MAX_IMPORT_ROWS", "ImportService"]
