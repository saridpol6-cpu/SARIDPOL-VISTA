"""Shared deterministic fixtures. No random data without a seed."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from saridpol_vista.data.models import Bar

BKK = timezone(timedelta(hours=7), "Asia/Bangkok")
START = datetime(2024, 1, 1, 7, 0, tzinfo=BKK)


@pytest.fixture
def make_bar():
    """Build a valid closed bar. Index 0 starts at 2024-01-01 07:00 +07:00."""

    def _make(
        index: int = 0,
        *,
        open_time: datetime | None = None,
        timeframe: str = "M5",
        minutes: int = 5,
        symbol: str = "BTCUSD",
        o: float = 100.0,
        h: float | None = None,
        l: float | None = None,
        c: float | None = None,
        volume: float = 10.0,
        available_time: datetime | None = None,
        close_time: datetime | None = None,
    ) -> Bar:
        bar_open = open_time or START + timedelta(minutes=minutes * index)
        close = o if c is None else c
        high = max(o, close) + 1.0 if h is None else h
        low = min(o, close) - 1.0 if l is None else l
        bar_close = bar_open + timedelta(minutes=minutes) if close_time is None else close_time
        return Bar(
            symbol=symbol,
            timeframe=timeframe,
            open_time=bar_open,
            close_time=bar_close,
            available_time=bar_close if available_time is None else available_time,
            open=o,
            high=high,
            low=low,
            close=close,
            volume=volume,
        )

    return _make
