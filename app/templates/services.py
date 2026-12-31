"""Templates domain service — business logic + transaction boundary."""
from __future__ import annotations

from app.coa.repositories import CoaRepository
from app.coa.validation import assert_linkable
from app.infra.audit import log as audit_log
from app.templates.defaults import TEMPLATE_SEEDS, install_default_templates
from app.templates.dto import (
    PreferenceIn,
    TemplateCreateIn,
    TemplateLineIn,
    TemplateTagIn,
    TemplateUpdateIn,
)
from app.templates.models import (
    JournalTemplate,
    JournalTemplateLine,
    JournalTemplateTag,
    UserTemplatePreference,
)
from app.templates.repositories import (
    PreferenceRepository,
    TemplateLineRepository,
    TemplateRepository,
    TemplateTagRepository,
)
from app.transactions.formula import FormulaEvaluator
from framework.base.service import ServiceBase
from framework.exceptions import Conflict, InvalidOperation, NotFound, ValidationFailed


class TemplateService(ServiceBase[TemplateRepository]):
    repository_class = TemplateRepository

    def __init__(
        self,
        repo: TemplateRepository | None = None,
        lines: TemplateLineRepository | None = None,
        tags: TemplateTagRepository | None = None,
        preferences: PreferenceRepository | None = None,
        accounts: CoaRepository | None = None,
    ):
        super().__init__(repo)
        self._lines = lines or TemplateLineRepository()
        self._tags = tags or TemplateTagRepository()
        self._preferences = preferences or PreferenceRepository()
        self._accounts = accounts or CoaRepository()

    def list_templates(
        self,
        *,
        search: str | None = None,
        category: str | None = None,
        active: bool | None = None,
        page: int = 1,
        per_page: int = 20,
    ) -> tuple[list[JournalTemplate], int]:
        return self._repo.list_templates(
            search=search,
            category=category,
            active=active,
            page=page,
            per_page=per_page,
        )

    def get_template(self, template_id: str) -> JournalTemplate:
        template = self._repo.get(template_id)
        if template is None:
            raise NotFound("template_not_found")
        return template

    def create(self, dto: TemplateCreateIn, *, actor_id: str) -> JournalTemplate:
        if self._repo.find_by_name(dto.name) is not None:
            raise Conflict("template_name_taken")
        if not dto.lines:
            raise ValidationFailed("template_requires_lines")

        template = JournalTemplate(
            name=dto.name,
            category=dto.category,
            cash_flow_category=dto.cash_flow_category,
            template_type=dto.template_type,
            description=dto.description,
            is_system=False,
            active=dto.active,
            version=dto.version,
            semantic_description=dto.semantic_description,
            keywords=dto.keywords,
            example_merchants=dto.example_merchants,
            merchant_patterns=dto.merchant_patterns,
            typical_amount_min=dto.typical_amount_min,
            typical_amount_max=dto.typical_amount_max,
        )
        self._attach_lines(template, dto.lines)

        self._repo.add(template)
        self._flush()
        audit_log(
            "template_created",
            user_id=actor_id,
            resource=f"templates/{template.id}",
            details={"name": template.name},
        )
        self._commit()
        return template

    def update(
        self, template_id: str, dto: TemplateUpdateIn, *, actor_id: str
    ) -> JournalTemplate:
        template = self.get_template(template_id)
        if template.is_system:
            raise InvalidOperation("system_template_not_editable")

        data = dto.model_dump(
            by_alias=False, exclude_unset=True, exclude={"lines"}
        )
        # is_system dimiliki service internal (spesifikasi
        # 00-master-overview §template) — tidak bisa di-
        # set lewat API, create selalu false.
        data.pop("is_system", None)
        if "name" in data:
            existing = self._repo.find_by_name(data["name"])
            if existing is not None and existing.id != template.id:
                raise Conflict("template_name_taken")

        nullable = {
            "cash_flow_category",
            "description",
            "semantic_description",
            "typical_amount_min",
            "typical_amount_max",
        }
        for key, value in data.items():
            if value is None and key not in nullable:
                continue
            setattr(template, key, value)

        if "lines" in dto.model_fields_set:
            if not dto.lines:
                raise ValidationFailed("template_requires_lines")
            self._update_lines(template, dto.lines)

        self._flush()
        audit_log(
            "template_updated",
            user_id=actor_id,
            resource=f"templates/{template.id}",
            details={"changed": sorted(data.keys())},
        )
        self._commit()
        return template

    def delete(self, template_id: str, *, actor_id: str) -> JournalTemplate:
        template = self.get_template(template_id)
        if template.is_system:
            raise InvalidOperation("system_template_not_deletable")
        if self._repo.find_template_reference(template_id):
            raise Conflict("template_used_in_transaction")

        self._repo.delete(template)
        audit_log(
            "template_deleted",
            user_id=actor_id,
            resource=f"templates/{template_id}",
            details={"name": template.name},
        )
        self._commit()
        return template

    def record_usage(
        self, template_id: str, *, actor_id: str | None = None
    ) -> JournalTemplate:
        template = self.get_template(template_id)
        self._repo.record_usage(template_id)
        if actor_id is not None:
            audit_log(
                "template_usage_recorded",
                user_id=actor_id,
                resource=f"templates/{template_id}",
                details={"name": template.name},
            )
        self._commit()
        return template

    def add_tag(
        self, template_id: str, dto: TemplateTagIn, *, actor_id: str
    ) -> JournalTemplateTag:
        self.get_template(template_id)
        if self._tags.find_by_tag(template_id, dto.tag) is not None:
            raise Conflict("template_tag_taken")
        tag = JournalTemplateTag(template_id=template_id, tag=dto.tag)
        self._tags.add(tag)
        self._flush()
        audit_log(
            "template_tag_added",
            user_id=actor_id,
            resource=f"templates/{template_id}",
            details={"tag": dto.tag},
        )
        self._commit()
        return tag

    def remove_tag(self, template_id: str, tag: str, *, actor_id: str) -> None:
        self.get_template(template_id)
        existing = self._tags.find_by_tag(template_id, tag)
        if existing is None:
            raise NotFound("template_tag_not_found")
        self._tags.delete(existing)
        audit_log(
            "template_tag_removed",
            user_id=actor_id,
            resource=f"templates/{template_id}",
            details={"tag": tag},
        )
        self._commit()

    def list_preferences(self, user_id: str) -> list[UserTemplatePreference]:
        return self._preferences.list_for_user(user_id)

    def set_preference(
        self, user_id: str, template_id: str, dto: PreferenceIn
    ) -> UserTemplatePreference:
        self.get_template(template_id)
        preference = self._preferences.find_for_user(user_id, template_id)
        if preference is None:
            preference = UserTemplatePreference(
                user_id=user_id,
                template_id=template_id,
                is_favorite=dto.is_favorite,
            )
            self._preferences.add(preference)
        else:
            preference.is_favorite = dto.is_favorite
        self._flush()
        audit_log(
            "template_preference_updated",
            user_id=user_id,
            resource=f"templates/{template_id}",
            details={"is_favorite": dto.is_favorite},
        )
        self._commit()
        return preference

    def defaults_status(
        self, *, seed_key: str = "default-templates"
    ) -> dict[str, bool]:
        if seed_key not in TEMPLATE_SEEDS:
            raise ValidationFailed("import_preset_not_found")
        applied = True
        for spec in TEMPLATE_SEEDS[seed_key]:
            existing = self._repo.find_by_name(spec[0])
            if existing is None or not existing.is_system:
                applied = False
                break
        return {"applied": applied}

    def install_defaults(
        self, *, actor_id: str, seed_key: str = "default-templates"
    ) -> dict[str, int]:
        if seed_key not in TEMPLATE_SEEDS:
            raise ValidationFailed("import_preset_not_found")
        result = install_default_templates(
            accounts=self._accounts,
            templates=self._repo,
            flush=self._flush,
            actor_id=actor_id,
            seed_key=seed_key,
        )
        self._commit()
        return result

    def _update_lines(
        self, template: JournalTemplate, lines: list[TemplateLineIn]
    ) -> None:
        """Update lines in place when their line_order set is unchanged.

        Replacing line rows would cascade-delete existing
        ``transaction_account_mappings`` (template_line_id FK CASCADE).
        When the submitted line set differs, replacement is only safe if
        no transaction references the template.
        """
        existing = {line.line_order: line for line in template.lines}
        new_orders = [line.line_order for line in lines]
        if len(new_orders) != len(set(new_orders)):
            raise ValidationFailed("duplicate_line_order")
        if set(existing) != set(new_orders):
            # Validate before deleting the current rows so a bad line
            # cannot leave the template emptied in the session.
            for line_in in lines:
                FormulaEvaluator.validate(line_in.formula)
                if line_in.account_id is not None:
                    assert_linkable(
                        self._accounts.get(line_in.account_id)
                    )
            if self._repo.find_template_reference(template.id):
                raise Conflict("template_used_in_transaction")
            template.lines.clear()
            self._flush()
            self._attach_lines(template, lines)
            return
        for line_in in lines:
            FormulaEvaluator.validate(line_in.formula)
            if line_in.account_id is not None:
                assert_linkable(self._accounts.get(line_in.account_id))
            line = existing[line_in.line_order]
            line.position = line_in.position
            line.formula = line_in.formula
            line.description = line_in.description
            line.account_id = line_in.account_id
            line.account_hint = line_in.account_hint
        self._flush()

    def _attach_lines(
        self, template: JournalTemplate, lines: list[TemplateLineIn]
    ) -> None:
        seen_orders: set[int] = set()
        for line_in in lines:
            if line_in.line_order in seen_orders:
                raise ValidationFailed("duplicate_line_order")
            seen_orders.add(line_in.line_order)
            FormulaEvaluator.validate(line_in.formula)

            if line_in.account_id is not None:
                # Header (grup) tidak bisa di-post ke
                # jurnal — line akan menghasilkan entry
                # ke akun grup.
                assert_linkable(self._accounts.get(line_in.account_id))

            template.lines.append(
                JournalTemplateLine(
                    line_order=line_in.line_order,
                    position=line_in.position,
                    formula=line_in.formula,
                    description=line_in.description,
                    account_id=line_in.account_id,
                    account_hint=line_in.account_hint,
                )
            )


__all__ = ["TemplateService"]
