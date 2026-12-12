"""Heikin-Ashi calculation and derived features (formula spec section 1)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from ..types import EPS, BarLike, clamp

SEEDS = ("synthetic", "raw_close")


@dataclass(frozen=True)
class HABar:
    """One Heikin-Ashi bar with its derived features."""

    open: float
    high: float
    low: float
    close: float
    direction: int
    body_ratio: float
    upper_wick_ratio: float
    lower_wick_ratio: float
    consecutive_count: int


class HeikinAshi:
    """Incremental HA calculator over closed bars only."""

    def __init__(self, seed: str = "synthetic") -> None:
        if seed not in SEEDS:
            raise ValueError(f"ha_seed must be one of {SEEDS}, got {seed!r}")
        self.seed = seed
        self._prev: HABar | None = None
        self._bars: list[HABar] = []

    def update(self, bar: BarLike) -> HABar:
        raw_open = float(bar.open)
        raw_high = float(bar.high)
        raw_low = float(bar.low)
        raw_close = float(bar.close)

        ha_close = (raw_open + raw_high + raw_low + raw_close) / 4.0
        if self._prev is None:
            if self.seed == "synthetic":
                ha_open = (raw_open + raw_close) / 2.0
            else:  # raw_close
                ha_open = raw_open
                ha_close = raw_close
        else:
            ha_open = (self._prev.open + self._prev.close) / 2.0

        ha_high = max(raw_high, ha_open, ha_close)
        ha_low = min(raw_low, ha_open, ha_close)

        if ha_close > ha_open:
            direction = 1
        elif ha_close < ha_open:
            direction = -1
        else:
            direction = 0

        ha_range = max(ha_high - ha_low, EPS)
        body = abs(ha_close - ha_open)
        upper_wick = (ha_high - max(ha_open, ha_close)) / ha_range
        lower_wick = (min(ha_open, ha_close) - ha_low) / ha_range

        if direction == 0:
            consecutive = 0
        elif self._prev is not None and self._prev.direction == direction:
            consecutive = self._prev.consecutive_count + 1
        else:
            consecutive = 1

        result = HABar(
            open=ha_open,
            high=ha_high,
            low=ha_low,
            close=ha_close,
            direction=direction,
            body_ratio=body / ha_range,
            upper_wick_ratio=upper_wick,
            lower_wick_ratio=lower_wick,
            consecutive_count=consecutive,
        )
        self._prev = result
        self._bars.append(result)
        return result

    @property
    def bars(self) -> tuple[HABar, ...]:
        return tuple(self._bars)

    @property
    def last(self) -> HABar | None:
        return self._prev


def ha_series(bars: Sequence[BarLike], seed: str = "synthetic") -> tuple[HABar, ...]:
    calc = HeikinAshi(seed=seed)
    return tuple(calc.update(bar) for bar in bars)


def ha_momentum(
    ha_bars: Sequence[HABar],
    atr_values: Sequence[float | None],
    window: int = 5,
) -> tuple[float | None, ...]:
    """``clamp((HA_Close[t] - HA_Close[t - n]) / (n * ATR[t]), -1, +1)``.

    ``atr_values`` must be aligned with ``ha_bars`` by index.
    """

    if window < 1:
        raise ValueError("momentum window must be >= 1")
    if len(atr_values) != len(ha_bars):
        raise ValueError("atr_values must be aligned with ha_bars")

    out: list[float | None] = []
    for index, ha_bar in enumerate(ha_bars):
        if index < window:
            out.append(None)
            continue
        atr = atr_values[index]
        if atr is None or atr <= 0:
            out.append(None)
            continue
        change = ha_bar.close - ha_bars[index - window].close
        out.append(clamp(change / (window * atr), -1.0, 1.0))
    return tuple(out)


def ha_persistence(
    ha_bars: Sequence[HABar],
    window: int = 5,
) -> tuple[float | None, ...]:
    """Share of bars in the trailing window that match the current direction."""

    if window < 1:
        raise ValueError("persistence window must be >= 1")

    out: list[float | None] = []
    for index, ha_bar in enumerate(ha_bars):
        if index + 1 < window:
            out.append(None)
            continue
        trailing = ha_bars[index + 1 - window : index + 1]
        same = sum(1 for item in trailing if item.direction == ha_bar.direction)
        out.append(same / window)
    return tuple(out)
