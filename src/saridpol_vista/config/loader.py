"""Strict configuration loader (docs/config-schema.md).

Rules enforced here:
- unknown keys are an error, not a warning;
- every value has a type and a range;
- no secret and no absolute path;
- live execution is blocked before PHASE 6;
- the resolved configuration gets a stable SHA-256 hash.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path, PurePosixPath
from typing import Any, Mapping

import yaml

from ..errors import ConfigError
from ..timeutil import resolve_timezone
from .schema import (
    MISSING,
    OPTIONAL_SECTIONS,
    REQUIRED_SECTIONS,
    SECTIONS,
    SECTION_TYPES,
    AppConfig,
    FieldSpec,
)

TOP_LEVEL_KEYS = ("version", "mode", "timezone", *SECTIONS)
MODES = ("backtest", "paper", "live")
REGIME_WEIGHT_KEYS = ("ema", "slope", "struct", "ha")
VALUE_WEIGHT_KEYS = ("accept", "distance", "slope", "continuity", "zone")


# -- value coercion --------------------------------------------------------


def _path_string(value: Any, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{path}: expected a non-empty path string")
    if PurePosixPath(value).is_absolute() or Path(value).is_absolute():
        raise ConfigError(f"{path}: absolute paths are not allowed, got {value!r}")
    if len(value) > 1 and value[1] == ":":
        raise ConfigError(f"{path}: Windows drive paths are not allowed, got {value!r}")
    if value.startswith("~"):
        raise ConfigError(f"{path}: home-relative paths are not allowed, got {value!r}")
    return value


def _number(value: Any, path: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"{path}: expected a number, got {value!r}")
    result = float(value)
    if result != result or result in (float("inf"), float("-inf")):
        raise ConfigError(f"{path}: expected a finite number, got {value!r}")
    return result


def _coerce(spec: FieldSpec, value: Any, path: str) -> Any:
    kind = spec.kind

    if kind == "int":
        if isinstance(value, bool) or not isinstance(value, int):
            raise ConfigError(f"{path}: expected an integer, got {value!r}")
        result: Any = value
    elif kind == "float":
        result = _number(value, path)
    elif kind == "bool":
        if not isinstance(value, bool):
            raise ConfigError(f"{path}: expected true or false, got {value!r}")
        result = value
    elif kind == "str":
        if not isinstance(value, str) or not value.strip():
            raise ConfigError(f"{path}: expected a non-empty string, got {value!r}")
        result = value
    elif kind == "enum":
        if not isinstance(value, str) or value not in (spec.choices or ()):
            raise ConfigError(f"{path}: expected one of {spec.choices}, got {value!r}")
        result = value
    elif kind == "path":
        result = _path_string(value, path)
    elif kind == "list_str":
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise ConfigError(f"{path}: expected a list of strings, got {value!r}")
        result = list(value)
    elif kind == "list_float":
        if not isinstance(value, list):
            raise ConfigError(f"{path}: expected a list of numbers, got {value!r}")
        result = [_number(item, f"{path}[{index}]") for index, item in enumerate(value)]
    elif kind == "map_float":
        if not isinstance(value, dict) or not value:
            raise ConfigError(f"{path}: expected a non-empty mapping of numbers")
        result = {}
        for key, item in value.items():
            if not isinstance(key, str) or not key:
                raise ConfigError(f"{path}: keys must be non-empty strings")
            result[key] = _number(item, f"{path}.{key}")
    elif kind == "list_map":
        if not isinstance(value, list):
            raise ConfigError(f"{path}: expected a list of mappings")
        result = []
        for index, item in enumerate(value):
            if not isinstance(item, dict):
                raise ConfigError(f"{path}[{index}]: expected a mapping")
            entry = {}
            for key, number in item.items():
                if not isinstance(key, str) or not key:
                    raise ConfigError(f"{path}[{index}]: keys must be non-empty strings")
                entry[key] = _number(number, f"{path}[{index}].{key}")
            result.append(entry)
    elif kind == "date":
        if isinstance(value, datetime):
            result = value.date()
        elif isinstance(value, date):
            result = value
        elif isinstance(value, str):
            try:
                result = date.fromisoformat(value)
            except ValueError as exc:
                raise ConfigError(f"{path}: expected an ISO date (YYYY-MM-DD), got {value!r}") from exc
        else:
            raise ConfigError(f"{path}: expected an ISO date (YYYY-MM-DD), got {value!r}")
    else:  # pragma: no cover - guarded by the schema table
        raise ConfigError(f"{path}: unsupported field kind {kind!r}")

    if spec.minimum is not None and result < spec.minimum:
        raise ConfigError(f"{path}: {result} is below the minimum {spec.minimum}")
    if spec.maximum is not None and result > spec.maximum:
        raise ConfigError(f"{path}: {result} is above the maximum {spec.maximum}")
    return result


# -- sections --------------------------------------------------------------


def _build_section(name: str, raw: Any) -> Any:
    if not isinstance(raw, Mapping):
        raise ConfigError(f"{name}: expected a mapping, got {type(raw).__name__}")

    specs = SECTIONS[name]
    unknown = sorted(set(raw) - set(specs))
    if unknown:
        raise ConfigError(f"{name}: unknown keys: {', '.join(unknown)}")

    values: dict[str, Any] = {}
    for field_name, spec in specs.items():
        path = f"{name}.{field_name}"
        if field_name not in raw:
            if spec.default is MISSING:
                raise ConfigError(f"{path}: required key is missing")
            values[field_name] = copy_default(spec.default)
            continue
        values[field_name] = _coerce(spec, raw[field_name], path)

    return SECTION_TYPES[name](**values)


def copy_default(value: Any) -> Any:
    if isinstance(value, list):
        return [copy_default(item) for item in value]
    if isinstance(value, dict):
        return {key: copy_default(item) for key, item in value.items()}
    return value


# -- cross-field checks ----------------------------------------------------


def _check_weights(weights: Mapping[str, float], expected: tuple[str, ...], path: str) -> None:
    missing = [key for key in expected if key not in weights]
    extra = [key for key in weights if key not in expected]
    if missing:
        raise ConfigError(f"{path}: missing weights: {', '.join(missing)}")
    if extra:
        raise ConfigError(f"{path}: unknown weights: {', '.join(extra)}")
    negative = [key for key, value in weights.items() if value < 0]
    if negative:
        raise ConfigError(f"{path}: weights must be >= 0: {', '.join(negative)}")
    if sum(weights.values()) <= 0:
        raise ConfigError(f"{path}: weights must sum to more than zero")


def _check_common(cfg: AppConfig) -> None:
    resolve_timezone(cfg.timezone)

    indicators = cfg.indicators
    if not (indicators.ema_fast < indicators.ema_slow < indicators.ema_trend):
        raise ConfigError("indicators: ema_fast < ema_slow < ema_trend is required")

    _check_weights(cfg.regime.weights, REGIME_WEIGHT_KEYS, "regime.weights")
    _check_weights(cfg.value.weights, VALUE_WEIGHT_KEYS, "value.weights")

    if len(set(asdict(cfg.timeframes).values())) != len(asdict(cfg.timeframes)):
        raise ConfigError("timeframes: every role must use a different timeframe")

    if len(cfg.symbol.aliases) != len(set(cfg.symbol.aliases)):
        raise ConfigError("symbol.aliases: duplicate alias")
    if cfg.symbol.name in cfg.symbol.aliases:
        raise ConfigError("symbol.aliases: the canonical name must not appear as an alias")

    if cfg.entry.active_mode not in cfg.entry.allowed_modes:
        raise ConfigError("entry.active_mode must be listed in entry.allowed_modes")

    for level in cfg.location.retracement_levels:
        if not 0 < level < 1:
            raise ConfigError("location.retracement_levels must be between 0 and 1")
    for level in cfg.location.extension_levels:
        if level <= 1:
            raise ConfigError("location.extension_levels must be greater than 1")
    if cfg.location.zone_width_max_atr < cfg.location.zone_width_atr:
        raise ConfigError(
            "location.zone_width_max_atr must be greater than or equal to zone_width_atr"
        )

    if cfg.regime.spread_baseline_min_samples > cfg.regime.spread_baseline_bars:
        raise ConfigError(
            "regime.spread_baseline_min_samples must not exceed spread_baseline_bars"
        )

    for level in cfg.objective.risk_multiples:
        if level <= 0:
            raise ConfigError("objective.risk_multiples must be greater than zero")

    for index, entry in enumerate(cfg.management.partial_close):
        if not {"at_r", "fraction"} <= set(entry):
            raise ConfigError(f"management.partial_close[{index}] needs at_r and fraction")
        if not 0 < entry["fraction"] <= 1:
            raise ConfigError(
                f"management.partial_close[{index}].fraction must be in (0, 1]"
            )

    if cfg.mode == "live":
        if not cfg.execution.allow_live:
            raise ConfigError("live mode requires execution.allow_live = true")
        raise ConfigError("live execution is not implemented before PHASE 6")
    if cfg.execution.allow_live:
        raise ConfigError("execution.allow_live must stay false before PHASE 6")

    if cfg.dashboard is not None and cfg.dashboard.enabled:
        if cfg.dashboard.host not in ("127.0.0.1", "localhost", "::1"):
            raise ConfigError("dashboard.host must be a loopback address")


# -- public API ------------------------------------------------------------


def parse_config(raw: Mapping[str, Any]) -> AppConfig:
    """Validate a raw mapping and return the frozen configuration."""

    if not isinstance(raw, Mapping):
        raise ConfigError("configuration root must be a mapping")

    unknown = sorted(set(raw) - set(TOP_LEVEL_KEYS))
    if unknown:
        raise ConfigError(f"unknown top-level keys: {', '.join(unknown)}")

    for key in ("version", "mode", "timezone", *REQUIRED_SECTIONS):
        if key not in raw:
            raise ConfigError(f"{key}: required key is missing")

    version = raw["version"]
    if isinstance(version, bool) or not isinstance(version, int) or version != 1:
        raise ConfigError(f"version: only schema version 1 is supported, got {version!r}")

    mode = raw["mode"]
    if not isinstance(mode, str) or mode not in MODES:
        raise ConfigError(f"mode: expected one of {MODES}, got {mode!r}")

    timezone_name = raw["timezone"]
    if not isinstance(timezone_name, str) or not timezone_name.strip():
        raise ConfigError("timezone: expected a non-empty string")

    sections: dict[str, Any] = {}
    for name in SECTIONS:
        if name in OPTIONAL_SECTIONS and name not in raw:
            sections[name] = None
            continue
        sections[name] = _build_section(name, raw[name])

    if mode == "backtest" and sections["backtest"] is None:
        raise ConfigError("backtest: section is required when mode = backtest")
    if sections["dashboard"] is None:
        sections["dashboard"] = SECTION_TYPES["dashboard"]()

    backtest = sections["backtest"]
    if backtest is not None and backtest.start > backtest.end:
        raise ConfigError("backtest: start must be on or before end")

    cfg = AppConfig(
        version=version,
        mode=mode,
        timezone=timezone_name,
        **sections,
    )
    _check_common(cfg)
    return cfg


def load_config(path: str | Path) -> AppConfig:
    """Read, validate and freeze a YAML configuration file."""

    file = Path(path)
    if not file.is_file():
        raise ConfigError(f"configuration file not found: {file}")
    try:
        raw = yaml.safe_load(file.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigError(f"configuration file {file} is not valid YAML: {exc}") from exc
    if raw is None:
        raise ConfigError(f"configuration file {file} is empty")
    return parse_config(raw)


def config_hash(cfg: AppConfig) -> str:
    """Stable SHA-256 of the resolved configuration (sorted keys, no spaces)."""

    payload = json.dumps(
        asdict(cfg),
        sort_keys=True,
        separators=(",", ":"),
        default=lambda value: value.isoformat() if isinstance(value, date) else str(value),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
