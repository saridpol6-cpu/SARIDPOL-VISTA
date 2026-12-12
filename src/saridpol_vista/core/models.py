"""Shared engine models: market context, reasons, results (PHASE 2).

Contracts come from docs/engine-interfaces.md. The core domain reads bars
through ``BarLike``, so it never imports the data layer.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timezone, tzinfo

from .types import BarLike

SEVERITIES = ("info", "warn", "block")


@dataclass(frozen=True)
class Reason:
    """A stable machine code plus a Thai and an English explanation."""

    code: str
    text_th: str
    text_en: str
    severity: str = "info"

    def __post_init__(self) -> None:
        if self.severity not in SEVERITIES:
            raise ValueError(f"unknown reason severity: {self.severity!r}")


@dataclass(frozen=True)
class TimeframeView:
    """Closed bars for one timeframe. The forming bar is never used."""

    timeframe: str
    closed_bars: tuple[BarLike, ...] = ()
    forming_bar: BarLike | None = None


@dataclass(frozen=True)
class SpreadSnapshot:
    """Spread data for one decision time, in price units.

    ``current`` is None when the feed did not publish a spread; missing data is
    never treated as a normal spread (audit F-05). ``history`` holds the spread
    of earlier closed bars and is the baseline for the anomaly test.
    """

    current: float | None
    history: tuple[float | None, ...] = ()
    unit: str = "price"
    source: str = "unknown"

    def __post_init__(self) -> None:
        if self.current is not None and self.current < 0:
            raise ValueError("spread.current must be >= 0 or None")
        if any(value is not None and value < 0 for value in self.history):
            raise ValueError("spread.history values must be >= 0 or None")


@dataclass(frozen=True)
class MarketContext:
    """Immutable input for one symbol at one decision time."""

    symbol: str
    decision_time: datetime
    mode: str
    spec: object
    timeframes: Mapping[str, TimeframeView]
    timezone: tzinfo = timezone.utc
    spread: SpreadSnapshot | None = None


@dataclass(frozen=True)
class EngineResult:
    """Base result. ``valid=False`` always comes with a blocking reason."""

    engine_id: str
    engine_version: str
    symbol: str
    decision_time: datetime
    input_snapshot_id: str
    reasons: tuple[Reason, ...]
    valid: bool


@dataclass(frozen=True)
class SwingPoint:
    swing_id: str
    kind: str
    price: float
    bar_index: int
    event_time: datetime
    confirmation_time: datetime
    strength: int
    label: str = ""


@dataclass(frozen=True)
class StructureEvent:
    event_id: str
    kind: str
    level: float
    close_confirmed: bool
    event_time: datetime
    confirmation_time: datetime
    invalidated_at: datetime | None = None
    direction: str = "none"
    parent_structure_id: str | None = None
    swing_id: str | None = None


@dataclass(frozen=True)
class ImpulseLeg:
    """A confirmed parent impulse leg: two swing IDs and their timestamps.

    Engine 04 accepts only this object as its Fibonacci anchor, so a pair of
    swings is never inferred from bar order alone (audit F-04).
    """

    leg_id: str
    direction: str
    start_swing_id: str
    end_swing_id: str
    start_price: float
    end_price: float
    start_bar_index: int
    end_bar_index: int
    start_time: datetime
    end_time: datetime
    confirmation_time: datetime
    valid: bool = True
    invalidated_at: datetime | None = None


@dataclass(frozen=True)
class Zone:
    zone_id: str
    zone_type: str
    ratio: float | None
    upper_price: float
    lower_price: float
    source_structure_id: str
    creation_timestamp: datetime
    invalidation_condition: str
    active: bool
    role: str = "reference"  # entry_candidate | target_projection | invalidation_risk | reference


@dataclass(frozen=True)
class RegimeEvidence:
    family: str
    score: float
    agrees: bool
    detail: str


@dataclass(frozen=True)
class CandleResult(EngineResult):
    timeframe: str
    ha_bars: tuple[object, ...]
    direction: int
    body_ratio: float
    upper_wick_ratio: float
    lower_wick_ratio: float
    consecutive_count: int
    body_change: float
    momentum: float | None
    persistence: float | None


@dataclass(frozen=True)
class ValueResult(EngineResult):
    timeframe: str
    vas: float  # signed directional acceptance, -1..+1
    reference_vwap: float | None
    anchored_vwap: float | None
    vwap_slope_atr: float | None
    distance_atr: float | None
    bars_above: int
    bars_below: int
    state: str
    value_zones: tuple[tuple[float, float], ...]
    migration: str
    acceptance: float = 0.0  # unsigned acceptance strength, 0..1
    directional_bias: str = "none"  # above | below | none
    component_scores: tuple[tuple[str, float], ...] = ()
    weights_applied: tuple[tuple[str, float], ...] = ()


@dataclass(frozen=True)
class StructureResult(EngineResult):
    timeframe: str
    state: str
    direction: str
    swings: tuple[SwingPoint, ...]
    events: tuple[StructureEvent, ...]
    active_structures: tuple[StructureEvent, ...]
    parent_structure_id: str | None
    invalidation_rule: str
    atr: float | None
    parent_leg: ImpulseLeg | None = None


@dataclass(frozen=True)
class RegimeResult(EngineResult):
    timeframe: str
    regime: str
    trend_direction: str
    trend_strength: int
    volatility_state: str
    confidence: float
    evidence: tuple[RegimeEvidence, ...]
    invalidation_conditions: tuple[str, ...]
    macro_trend: str = "unknown"  # up | down | flat | unknown (from ema_trend)
    macro_ema: float | None = None
    spread_state: str = "missing"  # normal | abnormal | missing | no_baseline
    spread_ratio: float | None = None
    spread_median: float | None = None


@dataclass(frozen=True)
class LocationResult(EngineResult):
    timeframe: str
    direction: str
    zones: tuple[Zone, ...]
    price_in_zone: bool
    nearest_zone_id: str | None
    invalidation_rule: str
    source_structure_id: str | None
    entry_zones: tuple[Zone, ...] = ()
    target_zones: tuple[Zone, ...] = ()
    invalidation_zones: tuple[Zone, ...] = ()
    price_in_entry_zone: bool = False
    price_in_invalidation_zone: bool = False
    entry_eligible: bool = False


# -- context helpers -------------------------------------------------------


def select_view(ctx: MarketContext, preferred: tuple[str, ...] = ("entry", "setup")):
    """Return the first non-empty timeframe view in preference order."""

    for role in preferred:
        view = ctx.timeframes.get(role)
        if view is not None and view.closed_bars:
            return view
    for role in sorted(ctx.timeframes):
        view = ctx.timeframes[role]
        if view.closed_bars:
            return view
    return None


def usable_bars(view, decision_time: datetime) -> tuple[BarLike, ...]:
    """Closed bars that were already available at ``decision_time``."""

    if view is None:
        return ()
    return tuple(
        bar
        for bar in view.closed_bars
        if bar.close_time <= decision_time and bar.available_time <= decision_time
    )


def input_snapshot_id(
    engine_id: str,
    symbol: str,
    decision_time: datetime,
    bars,
    extra: tuple = (),
) -> str:
    """Deterministic hash of the exact inputs used by an engine."""

    digest = hashlib.sha256()
    digest.update(f"{engine_id}|{symbol}|{decision_time.isoformat()}|{extra!r}".encode("utf-8"))
    for bar in bars:
        digest.update(
            (
                f"{bar.open_time.isoformat()}|{bar.close_time.isoformat()}|"
                f"{bar.available_time.isoformat()}|{bar.open!r}|{bar.high!r}|"
                f"{bar.low!r}|{bar.close!r}|{bar.volume!r};"
            ).encode("utf-8")
        )
    return digest.hexdigest()[:16]
