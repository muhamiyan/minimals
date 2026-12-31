"""Templates domain — re-exports bp, TemplateService, models, DTOs, presenters."""
from __future__ import annotations

from app.templates.api import bp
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
from app.templates.presenters import (
    PreferenceOut,
    TemplateLineOut,
    TemplateListOut,
    TemplateOut,
    TemplateTagOut,
)
from app.templates.services import TemplateService

__all__ = [
    "JournalTemplate",
    "JournalTemplateLine",
    "JournalTemplateTag",
    "PreferenceIn",
    "PreferenceOut",
    "TemplateCreateIn",
    "TemplateLineIn",
    "TemplateLineOut",
    "TemplateListOut",
    "TemplateOut",
    "TemplateService",
    "TemplateTagIn",
    "TemplateTagOut",
    "TemplateUpdateIn",
    "UserTemplatePreference",
    "bp",
]
