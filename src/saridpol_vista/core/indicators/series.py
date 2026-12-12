"""Series helpers shared by the engines."""

from __future__ import annotations

from collections.abc import Sequence

from .atr import ATR
from .heikin_ashi import HABar, HeikinAshi, ha_series
from .vwap import SessionVWAP, VWAPPoint
from ..types import BarLike


def atr_series(bars: Sequence[BarLike], period: int = 14) -> tuple[float | None, ...]:
    calc = ATR(period)
    return tuple(calc.update(bar) for bar in bars)


def vwap_series(
    bars: Sequence[BarLike],
    sessions: Sequence = (),
    *,
    tz,
    reset: str = "session",
) -> tuple[VWAPPoint | None, ...]:
    calc = SessionVWAP(sessions, tz=tz, reset=reset)
    return tuple(calc.update(bar) for bar in bars)


def mean_of(values: Sequence[float | None], window: int | None = None) -> float | None:
    usable = [value for value in values if value is not None]
    if window is not None:
        usable = usable[-window:]
    if not usable:
        return None
    return sum(usable) / len(usable)


def heikin_ashi(bars: Sequence[BarLike], seed: str = "synthetic") -> tuple[HABar, ...]:
    return ha_series(bars, seed)


__all__ = [
    "ATR",
    "HeikinAshi",
    "atr_series",
    "vwap_series",
    "mean_of",
    "heikin_ashi",
]
