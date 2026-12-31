"""Money configuration resolver — one source for currency scale/rounding."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import (
    ROUND_CEILING,
    ROUND_DOWN,
    ROUND_FLOOR,
    ROUND_HALF_DOWN,
    ROUND_HALF_EVEN,
    ROUND_HALF_UP,
    ROUND_UP,
    Decimal,
)

ROUNDING_MODES = (
    "HALF_UP",
    "HALF_EVEN",
    "HALF_DOWN",
    "DOWN",
    "UP",
    "FLOOR",
    "CEILING",
)

_DECIMAL_ROUNDING = {
    "HALF_UP": ROUND_HALF_UP,
    "HALF_EVEN": ROUND_HALF_EVEN,
    "HALF_DOWN": ROUND_HALF_DOWN,
    "DOWN": ROUND_DOWN,
    "UP": ROUND_UP,
    "FLOOR": ROUND_FLOOR,
    "CEILING": ROUND_CEILING,
}

UNIT_COST_SCALE = Decimal("0.0001")
_JOURNAL_QUANTUM = Decimal("1")
_MONEY_FRACTION_DIGITS = (0, 1, 2)


@dataclass(frozen=True)
class MoneyConfig:
    currency_code: str = "IDR"
    fraction_digits: int = 2
    rounding_mode: str = "HALF_UP"

    @property
    def decimal_rounding(self) -> str:
        return _DECIMAL_ROUNDING.get(self.rounding_mode, ROUND_HALF_UP)

    @property
    def quantum(self) -> Decimal:
        return Decimal(1).scaleb(-self.fraction_digits)

    def to_dict(self) -> dict[str, str | int]:
        return {
            "currencyCode": self.currency_code,
            "fractionDigits": self.fraction_digits,
            "roundingMode": self.rounding_mode,
        }


DEFAULT_MONEY_CONFIG = MoneyConfig()


_CACHE_KEY = "money_config"


def clear_money_config_cache() -> None:
    try:
        from framework.extensions import db

        db.session.info.pop(_CACHE_KEY, None)
    except Exception:
        pass


def get_money_config() -> MoneyConfig:
    """Current tenant money config; never raises (defaults pre-setup)."""
    try:
        from framework.extensions import db

        cached = db.session.info.get(_CACHE_KEY)
        if cached is not None:
            return cached
        from app.company.repositories import CompanyRepository

        result = _from_config(CompanyRepository().find_singleton())
        db.session.info[_CACHE_KEY] = result
        return result
    except Exception:
        try:
            from framework.extensions import db

            if not (
                db.session.new or db.session.dirty or db.session.deleted
            ):
                db.session.rollback()
        except Exception:
            pass
        return DEFAULT_MONEY_CONFIG


def _from_config(config) -> MoneyConfig:
    if config is None:
        return DEFAULT_MONEY_CONFIG
    digits = getattr(config, "money_fraction_digits", None)
    if digits not in _MONEY_FRACTION_DIGITS:
        digits = DEFAULT_MONEY_CONFIG.fraction_digits
    mode = (getattr(config, "rounding_mode", None) or "").strip().upper()
    if mode not in _DECIMAL_ROUNDING:
        mode = DEFAULT_MONEY_CONFIG.rounding_mode
    currency = (getattr(config, "currency_code", None) or "").strip().upper()
    return MoneyConfig(
        currency_code=currency or DEFAULT_MONEY_CONFIG.currency_code,
        fraction_digits=digits,
        rounding_mode=mode,
    )


def quantize_money(value: Decimal, config: MoneyConfig | None = None) -> Decimal:
    cfg = config or get_money_config()
    return value.quantize(cfg.quantum, rounding=cfg.decimal_rounding)


def quantize_journal(value: Decimal, config: MoneyConfig | None = None) -> Decimal:
    """Whole-unit journal quantization; rounding follows the money config."""
    cfg = config or get_money_config()
    return value.quantize(_JOURNAL_QUANTUM, rounding=cfg.decimal_rounding)


CURRENCY_FRACTION_DIGITS = {"IDR": 0, "JPY": 0}


def quantize_currency(
    value: Decimal,
    currency_code: str,
    config: MoneyConfig | None = None,
) -> Decimal:
    """Standard minor-unit quantization for a foreign transaction currency."""
    cfg = config or get_money_config()
    digits = CURRENCY_FRACTION_DIGITS.get(
        (currency_code or "").strip().upper(), 2
    )
    quantum = Decimal(1).scaleb(-digits)
    return value.quantize(quantum, rounding=cfg.decimal_rounding)


def quantize_unit_cost(value: Decimal) -> Decimal:
    """Unit-cost scale (4) keeps the existing HALF_UP engine."""
    return value.quantize(UNIT_COST_SCALE, rounding=ROUND_HALF_UP)


__all__ = [
    "CURRENCY_FRACTION_DIGITS",
    "DEFAULT_MONEY_CONFIG",
    "ROUNDING_MODES",
    "MoneyConfig",
    "clear_money_config_cache",
    "get_money_config",
    "quantize_currency",
    "quantize_journal",
    "quantize_money",
    "quantize_unit_cost",
]
