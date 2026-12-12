"""Symbol specification loader. No broker value is hardcoded here."""

from __future__ import annotations

from datetime import time
from pathlib import Path

import yaml

from ..errors import ConfigError, DataIntegrityError
from .models import CommissionSpec, Session, SpreadSpec, SwapSpec, SymbolSpec


def _time(value: object, field_name: str) -> time:
    if isinstance(value, str):
        try:
            hour, minute = value.split(":")
            return time(int(hour), int(minute))
        except (ValueError, TypeError) as exc:
            raise ConfigError(f"{field_name}: expected 'HH:MM', got {value!r}") from exc
    raise ConfigError(f"{field_name}: expected a string 'HH:MM', got {value!r}")


def _number(raw: dict, key: str, default: float | None = None) -> float:
    value = raw.get(key, default)
    if value is None:
        raise ConfigError(f"symbol spec is missing required field {key!r}")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"symbol spec field {key!r} must be a number")
    return float(value)


def parse_symbol_spec(raw: dict) -> SymbolSpec:
    if not isinstance(raw, dict):
        raise ConfigError("symbol spec must be a mapping")
    allowed = {
        "symbol",
        "aliases",
        "description",
        "contract_size",
        "tick_size",
        "tick_value",
        "volume_step",
        "volume_min",
        "volume_max",
        "digits",
        "currency",
        "spread",
        "commission",
        "swap",
        "sessions",
        "research",
    }
    unknown = sorted(set(raw) - allowed)
    if unknown:
        raise ConfigError(f"unknown symbol spec keys: {', '.join(unknown)}")

    symbol = raw.get("symbol")
    if not isinstance(symbol, str) or not symbol.strip():
        raise ConfigError("symbol spec needs a non-empty 'symbol'")

    aliases = raw.get("aliases", [])
    if not isinstance(aliases, list) or not all(isinstance(a, str) for a in aliases):
        raise ConfigError("symbol spec 'aliases' must be a list of strings")

    raw_sessions = raw.get("sessions", [])
    if not isinstance(raw_sessions, list):
        raise ConfigError("symbol spec 'sessions' must be a list")
    sessions: list[Session] = []
    for index, item in enumerate(raw_sessions):
        if not isinstance(item, dict):
            raise ConfigError(f"sessions[{index}] must be a mapping")
        unknown_session = sorted(
            set(item) - {"name", "day_from", "day_to", "start", "end", "continuous", "reset_time", "timezone"}
        )
        if unknown_session:
            raise ConfigError(
                f"sessions[{index}]: unknown keys {', '.join(unknown_session)}"
            )
        continuous = item.get("continuous", False)
        if not isinstance(continuous, bool):
            raise ConfigError(f"sessions[{index}].continuous must be true or false")
        timezone_name = item.get("timezone", "")
        if not isinstance(timezone_name, str):
            raise ConfigError(f"sessions[{index}].timezone must be a string")
        try:
            sessions.append(
                Session(
                    name=str(item.get("name", f"session_{index}")),
                    day_from=int(item.get("day_from", 1)),
                    day_to=int(item.get("day_to", 7)),
                    start=_time(item.get("start"), f"sessions[{index}].start"),
                    end=_time(item.get("end"), f"sessions[{index}].end"),
                    continuous=continuous,
                    reset_time=_time(item.get("reset_time", "00:00"), f"sessions[{index}].reset_time"),
                    timezone=timezone_name,
                )
            )
        except (KeyError, TypeError, DataIntegrityError) as exc:
            raise ConfigError(f"sessions[{index}] is invalid: {exc}") from exc

    currency = raw.get("currency", "USD")
    if not isinstance(currency, str) or not currency:
        raise ConfigError("symbol spec 'currency' must be a non-empty string")

    digits = raw.get("digits")
    point_size: float | None = None
    if digits is not None:
        if isinstance(digits, bool) or not isinstance(digits, int) or not (0 <= digits <= 10):
            raise ConfigError("symbol spec 'digits' must be an integer in 0..10")
        point_size = 10.0 ** (-digits)

    spread_spec: SpreadSpec | None = None
    raw_spread = raw.get("spread")
    if raw_spread is not None:
        if not isinstance(raw_spread, dict):
            raise ConfigError("symbol spec 'spread' must be a mapping")
        unknown_spread = sorted(set(raw_spread) - {"model", "typical_points", "max_points"})
        if unknown_spread:
            raise ConfigError(f"spread: unknown keys {', '.join(unknown_spread)}")
        typical = raw_spread.get("typical_points", 0)
        max_pts = raw_spread.get("max_points", 0)
        if isinstance(typical, bool) or not isinstance(typical, int):
            raise ConfigError("spread.typical_points must be an integer")
        if isinstance(max_pts, bool) or not isinstance(max_pts, int):
            raise ConfigError("spread.max_points must be an integer")
        try:
            spread_spec = SpreadSpec(
                model=str(raw_spread.get("model", "fixed")),
                typical_points=typical,
                max_points=max_pts,
            )
        except DataIntegrityError as exc:
            raise ConfigError(f"spread is invalid: {exc}") from exc

    commission_spec: CommissionSpec | None = None
    raw_comm = raw.get("commission")
    if raw_comm is not None:
        if not isinstance(raw_comm, dict):
            raise ConfigError("symbol spec 'commission' must be a mapping")
        unknown_comm = sorted(set(raw_comm) - {"model", "value", "side", "currency"})
        if unknown_comm:
            raise ConfigError(f"commission: unknown keys {', '.join(unknown_comm)}")
        try:
            commission_spec = CommissionSpec(
                model=str(raw_comm.get("model", "per_lot")),
                value=_number(raw_comm, "value", 0.0),
                side=str(raw_comm.get("side", "round_turn")),
                currency=str(raw_comm.get("currency", currency)),
            )
        except DataIntegrityError as exc:
            raise ConfigError(f"commission is invalid: {exc}") from exc

    swap_spec: SwapSpec | None = None
    raw_swap = raw.get("swap")
    if raw_swap is not None:
        if not isinstance(raw_swap, dict):
            raise ConfigError("symbol spec 'swap' must be a mapping")
        unknown_swap = sorted(
            set(raw_swap) - {"long_per_lot", "short_per_lot", "unit", "rollover_hour_utc"}
        )
        if unknown_swap:
            raise ConfigError(f"swap: unknown keys {', '.join(unknown_swap)}")
        rollover = raw_swap.get("rollover_hour_utc", 0)
        if isinstance(rollover, bool) or not isinstance(rollover, int):
            raise ConfigError("swap.rollover_hour_utc must be an integer")
        try:
            swap_spec = SwapSpec(
                long_per_lot=_number(raw_swap, "long_per_lot", 0.0),
                short_per_lot=_number(raw_swap, "short_per_lot", 0.0),
                unit=str(raw_swap.get("unit", "currency_per_lot_day")),
                rollover_hour_utc=rollover,
            )
        except DataIntegrityError as exc:
            raise ConfigError(f"swap is invalid: {exc}") from exc

    try:
        return SymbolSpec(
            symbol=symbol,
            aliases=tuple(aliases),
            contract_size=_number(raw, "contract_size"),
            tick_size=_number(raw, "tick_size"),
            tick_value=_number(raw, "tick_value"),
            volume_step=_number(raw, "volume_step"),
            volume_min=_number(raw, "volume_min"),
            volume_max=_number(raw, "volume_max"),
            sessions=tuple(sessions),
            currency=currency,
            digits=digits,
            point_size=point_size,
            spread=spread_spec,
            commission=commission_spec,
            swap=swap_spec,
        )
    except DataIntegrityError as exc:
        raise ConfigError(f"symbol spec {symbol!r} is invalid: {exc}") from exc


def load_symbol_spec(path: str | Path) -> SymbolSpec:
    file = Path(path)
    if not file.is_file():
        raise ConfigError(f"symbol spec file not found: {file}")
    try:
        raw = yaml.safe_load(file.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigError(f"symbol spec {file} is not valid YAML: {exc}") from exc
    return parse_symbol_spec(raw)
