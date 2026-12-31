"""Date format setting — valid patterns and boot resolver."""
from __future__ import annotations

DATE_FORMATS = (
    "dd-mm-yyyy",
    "dd/mm/yyyy",
    "dd.mm.yyyy",
    "mm-dd-yyyy",
    "mm/dd/yyyy",
    "yyyy-mm-dd",
    "dd MMM yyyy",
)
DEFAULT_DATE_FORMAT = "dd-mm-yyyy"


def normalize_date_format(value: str | None) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    return cleaned if cleaned in DATE_FORMATS else None


def get_date_format() -> str:
    """Current tenant date format; never raises (defaults pre-setup)."""
    try:
        from app.company.repositories import CompanyRepository

        config = CompanyRepository().find_singleton()
        return (
            normalize_date_format(getattr(config, "date_format", None))
            or DEFAULT_DATE_FORMAT
        )
    except Exception:
        try:
            from framework.extensions import db

            if not (
                db.session.new or db.session.dirty or db.session.deleted
            ):
                db.session.rollback()
        except Exception:
            pass
        return DEFAULT_DATE_FORMAT


__all__ = [
    "DATE_FORMATS",
    "DEFAULT_DATE_FORMAT",
    "get_date_format",
    "normalize_date_format",
]
