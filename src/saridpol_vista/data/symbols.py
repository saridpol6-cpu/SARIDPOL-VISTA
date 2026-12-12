"""Symbol specification loader. No broker value is hardcoded here."""

from __future__ import annotations

from datetime import time
from pathlib import Path

import yaml

from ..errors import ConfigError, DataIntegrityError
from .models import Session, SymbolSpec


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
