"""Shared deterministic fixtures. No random data without a seed."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from saridpol_vista.config import load_config
from saridpol_vista.core.models import MarketContext, TimeframeView
from saridpol_vista.data.models import Bar

BKK = timezone(timedelta(hours=7), "Asia/Bangkok")
START = datetime(2024, 1, 1, 7, 0, tzinfo=BKK)
ROOT = Path(__file__).resolve().parents[1]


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


@pytest.fixture(scope="session")
def app_config():
    """The reference configuration from configs/default.yaml."""

    return load_config(ROOT / "configs" / "default.yaml")


@pytest.fixture
def make_closes(make_bar):
    """Build a bar series from a list of closes (symmetric wicks)."""

    def _make(closes, *, spread: float = 0.5, volume: float = 10.0, minutes: int = 5):
        return [
            make_bar(
                index,
                o=close,
                h=close + spread,
                l=close - spread,
                c=close,
                volume=volume,
                minutes=minutes,
            )
            for index, close in enumerate(closes)
        ]

    return _make


@pytest.fixture
def make_context():
    """Build an immutable MarketContext for one timeframe."""

    def _make(
        bars,
        *,
        decision_time: datetime | None = None,
        role: str = "entry",
        timeframe: str = "M5",
        sessions=(),
        spec=None,
        spread=None,
    ) -> MarketContext:
        view = TimeframeView(timeframe=timeframe, closed_bars=tuple(bars))
        if spec is None:
            spec = SimpleNamespace(sessions=tuple(sessions))
        return MarketContext(
            symbol="BTCUSD",
            decision_time=decision_time or bars[-1].close_time,
            mode="backtest",
            spec=spec,
            timeframes={role: view},
            timezone=BKK,
            spread=spread,
        )

    return _make
