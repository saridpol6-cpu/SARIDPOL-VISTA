"""Structural types used by the core domain.

The core domain must not import the data layer (see ARCHITECTURE.md). It reads
bars through this protocol, and ``data.models.Bar`` satisfies it.
"""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

EPS = 1e-12


class BarLike(Protocol):
    symbol: str
    timeframe: str
    open_time: datetime
    close_time: datetime
    available_time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


class SessionLike(Protocol):
    name: str
    day_from: int
    day_to: int
    start: object  # datetime.time
    end: object  # datetime.time


def clamp(value: float, low: float, high: float) -> float:
    if low > high:
        low, high = high, low
    return max(low, min(high, value))
