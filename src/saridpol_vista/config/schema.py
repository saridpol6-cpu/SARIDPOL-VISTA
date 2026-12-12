"""Configuration schema as data (docs/config-schema.md).

Each section table is the single source of truth. The loader validates values
against it, and the frozen section classes are built from it, so no field is
defined twice.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field as dc_field, make_dataclass
from typing import Any

from ..data.models import TIMEFRAME_MINUTES


class _Missing:
    def __repr__(self) -> str:  # pragma: no cover - error message aid
        return "<required>"


MISSING = _Missing()


@dataclass(frozen=True)
class FieldSpec:
    """One configuration field: kind, default, range and allowed values."""

    kind: str
    default: Any = MISSING
    minimum: float | None = None
    maximum: float | None = None
    choices: tuple[str, ...] | None = None


TIMEFRAME_CHOICES = tuple(TIMEFRAME_MINUTES)

SECTIONS: dict[str, dict[str, FieldSpec]] = {
    "logging": {
        "level": FieldSpec("enum", "INFO", choices=("DEBUG", "INFO", "WARNING", "ERROR")),
        "max_file_mb": FieldSpec("int", 10, 1, 200),
        "rotate_count": FieldSpec("int", 3, 1, 20),
        "console": FieldSpec("bool", True),
    },
    "data": {
        "source": FieldSpec("enum", "csv", choices=("csv", "sqlite", "mt5")),
        "dir": FieldSpec("path", "./data/history"),
        "max_bars_in_memory": FieldSpec("int", 5000, 500, 100000),
        "reject_gaps": FieldSpec("bool", True),
        "duplicate_policy": FieldSpec("enum", "error", choices=("error", "drop")),
    },
    "symbol": {
        "name": FieldSpec("str", "BTCUSD"),
        "aliases": FieldSpec("list_str", ["BTCUSDm"]),
        "spec_file": FieldSpec("path", "configs/symbols/BTCUSD.yaml"),
    },
    "timeframes": {
        "macro": FieldSpec("enum", "D1", choices=TIMEFRAME_CHOICES),
        "structure": FieldSpec("enum", "H4", choices=TIMEFRAME_CHOICES),
        "context": FieldSpec("enum", "H1", choices=TIMEFRAME_CHOICES),
        "setup": FieldSpec("enum", "M15", choices=TIMEFRAME_CHOICES),
        "entry": FieldSpec("enum", "M5", choices=TIMEFRAME_CHOICES),
        "execution": FieldSpec("enum", "M1", choices=TIMEFRAME_CHOICES),
    },
    "indicators": {
        "atr_period": FieldSpec("int", 14, 2, 200),
        "ema_fast": FieldSpec("int", 20, 2, 200),
        "ema_slow": FieldSpec("int", 50, 5, 400),
        "ema_trend": FieldSpec("int", 200, 20, 1000),
        "vwap_session_reset": FieldSpec("enum", "session", choices=("session", "day", "none")),
        "vwap_slope_lookback": FieldSpec("int", 10, 2, 100),
    },
    "candle": {
        "ha_seed": FieldSpec("enum", "synthetic", choices=("synthetic", "raw_close")),
        "momentum_window": FieldSpec("int", 5, 2, 100),
        "body_ratio_threshold": FieldSpec("float", 0.45, 0.0, 1.0),
    },
    "regime": {
        "trend_threshold": FieldSpec("float", 0.45, 0.0, 1.0),
        "min_evidence_families": FieldSpec("int", 3, 1, 4),
        "volatility_expansion_ratio": FieldSpec("float", 1.6, 0.1, 10.0),
        "transition_lookback": FieldSpec("int", 5, 1, 100),
        "abnormal_atr_multiple": FieldSpec("float", 4.0, 0.1, 50.0),
        "abnormal_spread_multiple": FieldSpec("float", 5.0, 0.1, 50.0),
        "spread_baseline_bars": FieldSpec("int", 60, 2, 5000),
        "spread_baseline_min_samples": FieldSpec("int", 20, 1, 5000),
        "macro_trend_filter": FieldSpec("bool", True),
        "weights": FieldSpec("map_float", {"ema": 0.30, "slope": 0.25, "struct": 0.30, "ha": 0.15}),
    },
    "value": {
        "window": FieldSpec("int", 20, 2, 1000),
        "distance_cap_atr": FieldSpec("float", 2.0, 0.1, 20.0),
        "slope_cap": FieldSpec("float", 0.25, 0.01, 10.0),
        "zone_cap": FieldSpec("int", 4, 1, 100),
        "accept_threshold": FieldSpec("float", 0.55, 0.0, 1.0),
        "balanced_band": FieldSpec("float", 0.20, 0.0, 1.0),
        "weights": FieldSpec(
            "map_float",
            {"accept": 0.30, "distance": 0.20, "slope": 0.20, "continuity": 0.15, "zone": 0.15},
        ),
    },
    "structure": {
        "swing_strength": FieldSpec("int", 2, 1, 10),
        "confirm_bars": FieldSpec("int", 2, 1, 10),
        "max_backtrack_bars": FieldSpec("int", 200, 10, 10000),
        "min_swing_atr": FieldSpec("float", 0.5, 0.0, 50.0),
        "sweep_lookback": FieldSpec("int", 10, 1, 100),
    },
    "location": {
        "retracement_levels": FieldSpec("list_float", [0.382, 0.5, 0.618, 0.786]),
        "extension_levels": FieldSpec("list_float", [1.272, 1.618]),
        "zone_width_atr": FieldSpec("float", 0.25, 0.01, 5.0),
        "zone_width_max_atr": FieldSpec("float", 0.75, 0.01, 10.0),
        "require_confirmed_structure": FieldSpec("bool", True),
        "max_leg_age_bars": FieldSpec("int", 200, 1, 100000),
    },
    "entry": {
        "allowed_modes": FieldSpec("list_str", ["A_proactive", "B_confirmed"]),
        "active_mode": FieldSpec("enum", "B_confirmed", choices=("A_proactive", "B_confirmed")),
        "max_risk_atr": FieldSpec("float", 1.5, 0.1, 20.0),
        "momentum_threshold": FieldSpec("float", 0.35, 0.0, 1.0),
        "setup_ttl_bars": FieldSpec("int", 12, 1, 1000),
        # Provisional R08 research defaults (DEC-02 Option A) — require PHASE 4 backtest
        "failed_continuation_max_body_ratio": FieldSpec("float", 0.30, 0.05, 0.8),
        "box_lookback_bars": FieldSpec("int", 20, 3, 200),
        "box_max_atr": FieldSpec("float", 2.5, 0.2, 20.0),
        "box_retest_tolerance_atr": FieldSpec("float", 0.25, 0.01, 5.0),
        "session_open_window_bars": FieldSpec("int", 3, 1, 50),
    },
    "objective": {
        "target_model": FieldSpec("enum", "structural", choices=("risk_multiple", "structural", "mixed")),
        "risk_multiples": FieldSpec("list_float", [1.0, 2.0, 3.0]),
        "min_net_rr": FieldSpec("float", 1.5, 0.0, 20.0),
        "slippage_points": FieldSpec("int", 5, 0, 1000),
    },
    "management": {
        "breakeven_at_r": FieldSpec("float", 1.0, 0.0, 100.0),
        "trail_start_r": FieldSpec("float", 1.5, 0.0, 100.0),
        "trail_distance_r": FieldSpec("float", 0.5, 0.0, 100.0),
        "partial_close": FieldSpec("list_map", [{"at_r": 1.0, "fraction": 0.5}]),
        "time_exit_bars": FieldSpec("int", 288, 1, 100000),
        "structure_exit": FieldSpec("bool", True),
    },
    "risk": {
        "risk_per_trade_pct": FieldSpec("float", 0.5, 0.0, 100.0),
        "max_daily_loss_pct": FieldSpec("float", 2.0, 0.0, 100.0),
        "max_daily_drawdown_pct": FieldSpec("float", 3.0, 0.0, 100.0),
        "max_total_drawdown_pct": FieldSpec("float", 10.0, 0.0, 100.0),
        "max_open_positions": FieldSpec("int", 1, 1, 100),
        "max_aggregate_exposure_pct": FieldSpec("float", 20.0, 0.0, 1000.0),
        "max_correlated_exposure_pct": FieldSpec("float", 10.0, 0.0, 1000.0),
        "max_portfolio_risk_pct": FieldSpec("float", 1.5, 0.0, 100.0),
        "max_spread_atr": FieldSpec("float", 0.15, 0.0, 100.0),
        "duplicate_order_window_s": FieldSpec("int", 30, 0, 3600),
        "emergency_stop": FieldSpec("bool", False),
    },
    "execution": {
        "adapter": FieldSpec("enum", "paper", choices=("paper", "mt5")),
        "order_timeout_s": FieldSpec("int", 10, 1, 600),
        "retry_count": FieldSpec("int", 1, 0, 10),
        "allow_live": FieldSpec("bool", False),
    },
    "backtest": {
        "start": FieldSpec("date"),
        "end": FieldSpec("date"),
        "spread_model": FieldSpec("enum", "fixed", choices=("fixed", "variable")),
        "spread_points": FieldSpec("int", 20, 0, 10000),
        "commission_per_lot": FieldSpec("float", 0.0, 0.0, 100000.0),
        "slippage_points": FieldSpec("int", 5, 0, 1000),
        "execution_delay_bars": FieldSpec("int", 1, 0, 100),
        "partial_fill": FieldSpec("bool", False),
        "random_seed": FieldSpec("int", 42, 0, 2**31 - 1),
        "walk_forward_windows": FieldSpec("int", 0, 0, 1000),
        "out_of_sample_pct": FieldSpec("float", 0.30, 0.0, 1.0),
    },
    "dashboard": {
        "enabled": FieldSpec("bool", False),
        "host": FieldSpec("str", "127.0.0.1"),
        "port": FieldSpec("int", 8080, 1, 65535),
        "refresh_ms": FieldSpec("int", 1000, 10, 60000),
    },
}

# Section name -> generated class name.
SECTION_CLASSES: dict[str, str] = {
    "logging": "LoggingConfig",
    "data": "DataConfig",
    "symbol": "SymbolConfig",
    "timeframes": "TimeframesConfig",
    "indicators": "IndicatorsConfig",
    "candle": "CandleConfig",
    "regime": "RegimeConfig",
    "value": "ValueConfig",
    "structure": "StructureConfig",
    "location": "LocationConfig",
    "entry": "EntryConfig",
    "objective": "ObjectiveConfig",
    "management": "ManagementConfig",
    "risk": "RiskConfig",
    "execution": "ExecutionConfig",
    "backtest": "BacktestConfig",
    "dashboard": "DashboardConfig",
}

OPTIONAL_SECTIONS = ("backtest", "dashboard")
REQUIRED_SECTIONS = tuple(name for name in SECTIONS if name not in OPTIONAL_SECTIONS)


def _section_class(name: str, specs: dict[str, FieldSpec]) -> type:
    params = []
    for field_name, spec in specs.items():
        if spec.default is MISSING:
            params.append((field_name, Any, dc_field(default=MISSING)))
        elif isinstance(spec.default, (list, dict)):
            params.append(
                (field_name, Any, dc_field(default_factory=lambda value=copy.deepcopy(spec.default): value))
            )
        else:
            params.append((field_name, Any, dc_field(default=spec.default)))
    return make_dataclass(SECTION_CLASSES[name], params, frozen=True)


SECTION_TYPES: dict[str, type] = {
    name: _section_class(name, specs) for name, specs in SECTIONS.items()
}


@dataclass(frozen=True)
class AppConfig:
    """Resolved, validated configuration. Immutable for the whole run."""

    version: int
    mode: str
    timezone: str
    logging: Any
    data: Any
    symbol: Any
    timeframes: Any
    indicators: Any
    candle: Any
    regime: Any
    value: Any
    structure: Any
    location: Any
    entry: Any
    objective: Any
    management: Any
    risk: Any
    execution: Any
    backtest: Any = None
    dashboard: Any = None
