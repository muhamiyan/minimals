"""Templates domain repositories — query & persistence, tanpa commit."""
from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import inspect, or_, text

from app.templates.models import (
    JournalTemplate,
    JournalTemplateLine,
    JournalTemplateTag,
    UserTemplatePreference,
)
from framework.base.repository import RepositoryBase
from framework.extensions import db


class TemplateRepository(RepositoryBase[JournalTemplate]):
    model = JournalTemplate

    def find_by_name(self, name: str) -> JournalTemplate | None:
        return self.find_one(name=name)

    def find_template_reference(self, template_id: str) -> bool:
        """Delete guard: template masih dipakai transaksi atau draft.

        FK ke template SET NULL — hapus template akan memutus
        draft (tidak bisa di-post lagi) dan menghapus jejak
        akun per-line (cascade).
        """
        inspector = inspect(db.engine)
        for table in ("transactions", "draft_transactions"):
            if not inspector.has_table(table):
                continue
            hit = db.session.execute(
                text(
                    f"SELECT 1 FROM {table} "
                    f"WHERE journal_template_id = :tid LIMIT 1"
                ),
                {"tid": template_id},
            ).first()
            if hit is not None:
                return True
        return False

    def list_templates(
        self,
        *,
        search: str | None = None,
        category: str | None = None,
        active: bool | None = None,
        page: int = 1,
        per_page: int = 20,
    ) -> tuple[list[JournalTemplate], int]:
        q = db.session.query(JournalTemplate)
        if search:
            like = f"%{search}%"
            q = q.filter(
                or_(
                    JournalTemplate.name.ilike(like),
                    JournalTemplate.description.ilike(like),
                )
            )
        if category:
            q = q.filter(JournalTemplate.category == category.upper())
        if active is not None:
            q = q.filter(JournalTemplate.active == active)
        total = q.count()
        items = (
            q.order_by(JournalTemplate.name)
            .offset((page - 1) * per_page)
            .limit(per_page)
            .all()
        )
        return items, total

    def record_usage(self, template_id: str) -> None:
        db.session.execute(
            db.update(JournalTemplate)
            .where(JournalTemplate.id == template_id)
            .values(
                usage_count=JournalTemplate.usage_count + 1,
                last_used_at=datetime.now(UTC),
            )
        )


class TemplateLineRepository(RepositoryBase[JournalTemplateLine]):
    model = JournalTemplateLine

    def find_for_template(self, template_id: str) -> list[JournalTemplateLine]:
        return self.find(template_id=template_id)


class TemplateTagRepository(RepositoryBase[JournalTemplateTag]):
    model = JournalTemplateTag

    def find_by_tag(self, template_id: str, tag: str) -> JournalTemplateTag | None:
        return self.find_one(template_id=template_id, tag=tag)


class PreferenceRepository(RepositoryBase[UserTemplatePreference]):
    model = UserTemplatePreference

    def find_for_user(self, user_id: str, template_id: str) -> UserTemplatePreference | None:
        return self.find_one(user_id=user_id, template_id=template_id)

    def list_for_user(self, user_id: str) -> list[UserTemplatePreference]:
        return (
            db.session.query(UserTemplatePreference)
            .filter(UserTemplatePreference.user_id == user_id)
            .order_by(UserTemplatePreference.template_id)
            .all()
        )


__all__ = [
    "PreferenceRepository",
    "TemplateLineRepository",
    "TemplateRepository",
    "TemplateTagRepository",
]
