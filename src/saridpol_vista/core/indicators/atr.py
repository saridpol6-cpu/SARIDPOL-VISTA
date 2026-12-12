"""ATR with Wilder smoothing (formula spec section 2)."""

from __future__ import annotations

from ..types import BarLike


class ATR:
    """Incremental ATR.

    ``TR[0] = high - low`` (no previous close). The first ATR is the simple
    mean of the first ``period`` true ranges, then Wilder smoothing applies.
    ``update`` returns None until the first value exists.
    """

    def __init__(self, period: int = 14) -> None:
        if not isinstance(period, int) or isinstance(period, bool) or period < 1:
            raise ValueError("ATR period must be a positive integer")
        self.period = period
        self._prev_close: float | None = None
        self._tr_count = 0
        self._tr_sum = 0.0
        self._value: float | None = None

    def update(self, bar: BarLike) -> float | None:
        high = float(bar.high)
        low = float(bar.low)
        if self._prev_close is None:
            true_range = high - low
        else:
            prev = self._prev_close
            true_range = max(high - low, abs(high - prev), abs(low - prev))
        self._prev_close = float(bar.close)

        if self._value is None:
            self._tr_count += 1
            self._tr_sum += true_range
            if self._tr_count == self.period:
                self._value = self._tr_sum / self.period
        else:
            self._value = (self._value * (self.period - 1) + true_range) / self.period
        return self._value

    @property
    def value(self) -> float | None:
        return self._value

    def reset(self) -> None:
        self._prev_close = None
        self._tr_count = 0
        self._tr_sum = 0.0
        self._value = None
