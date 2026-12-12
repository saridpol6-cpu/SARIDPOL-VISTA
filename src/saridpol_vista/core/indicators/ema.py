"""Exponential moving average (formula spec section 3)."""

from __future__ import annotations

from math import isfinite


class EMA:
    """Incremental EMA with ``EMA[0] = C[0]`` and ``alpha = 2 / (period + 1)``."""

    def __init__(self, period: int) -> None:
        if not isinstance(period, int) or isinstance(period, bool) or period < 1:
            raise ValueError("EMA period must be a positive integer")
        self.period = period
        self._alpha = 2.0 / (period + 1.0)
        self._value: float | None = None

    def update(self, value: float) -> float:
        value = float(value)
        if not isfinite(value):
            raise ValueError(f"EMA input must be finite, got {value!r}")
        if self._value is None:
            self._value = value
        else:
            self._value = self._alpha * value + (1.0 - self._alpha) * self._value
        return self._value

    @property
    def value(self) -> float | None:
        return self._value

    def reset(self) -> None:
        self._value = None


def ema_series(values, period: int) -> tuple[float | None, ...]:
    """EMA over a sequence; entries before the first value are None."""

    indicator = EMA(period)
    return tuple(indicator.update(value) if value is not None else None for value in values)
