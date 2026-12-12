"""Unit tests for all 9 Engine 06 trigger predicates (DEC-02 Option A)."""

from __future__ import annotations

from datetime import datetime, time, timedelta, timezone
from types import SimpleNamespace

from saridpol_vista.core.engines.entry import (
    trigger_box_break_retest,
    trigger_failed_continuation,
    trigger_first_directional,
    trigger_micro_break,
    trigger_micro_shift,
    trigger_momentum_confirm,
    trigger_session_open,
    trigger_sweep_then_close_back,
    trigger_tight_invalidation,
)
from saridpol_vista.core.models import StructureEvent
from saridpol_vista.data.models import Bar, Session


def _bar(idx: int, o: float, h: float, l: float, c: float, vol: float = 100.0) -> Bar:
    t0 = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc) + timedelta(minutes=5 * idx)
    t1 = t0 + timedelta(minutes=5)
    return Bar("BTCUSD", "M5", t0, t1, t1, o, h, l, c, vol)


def test_sweep_then_close_back_pos_and_neg() -> None:
    bars = [_bar(0, 100, 101, 99, 100), _bar(1, 100, 102, 98.5, 101)]
    ev = StructureEvent(
        event_id="EV-1",
        kind="SWEEP",
        level=99.5,
        close_confirmed=False,
        event_time=bars[-1].close_time,
        confirmation_time=bars[-1].close_time,
        direction="down",
    )
    hit = trigger_sweep_then_close_back(bars, "buy", SimpleNamespace(events=(ev,)), atr=5.0, max_risk_atr=1.5)
    assert hit is not None
    assert hit.trigger_type == "sweep_then_close_back"
    assert hit.trigger_price == 101.0

    # Negative: risk exceeds cap
    miss = trigger_sweep_then_close_back(bars, "buy", SimpleNamespace(events=(ev,)), atr=1.0, max_risk_atr=1.5)
    assert miss is None


def test_micro_shift_and_micro_break() -> None:
    # Build clear micro swing high at index 2 (105) and swing low at index 4 (99), then break up on index 7
    prices = [
        (100, 101, 99.5, 100.5),
        (100.5, 103, 100, 102.5),
        (102.5, 105, 102, 104),
        (104, 104, 101, 101.5),
        (101.5, 102, 99, 100.5),
        (100.5, 103, 100, 102.5),
        (102.5, 104.5, 102, 104),
        (104, 107, 103.5, 106),
    ]
    bars = [_bar(i, *ohlc) for i, ohlc in enumerate(prices)]
    hit_shift = trigger_micro_shift(bars, "buy", swing_strength=2, atr=10.0, max_risk_atr=1.5)
    assert hit_shift is not None and hit_shift.trigger_price == 106.0
    hit_brk = trigger_micro_break(bars, "buy", swing_strength=2, invalidation_price=100.0, atr=10.0, max_risk_atr=1.5)
    assert hit_brk is not None
    assert trigger_micro_break(bars[:-1], "buy", swing_strength=2, invalidation_price=100.0, atr=10.0, max_risk_atr=1.5) is None


def test_failed_continuation_pos_and_neg() -> None:
    bars = [_bar(0, 100, 101, 99, 100), _bar(1, 100, 100.5, 98, 98.5), _bar(2, 98.8, 100, 98.2, 99.2)]
    assert trigger_failed_continuation(bars, "buy", body_ratio=0.20, max_body_ratio=0.30, atr=5.0, max_risk_atr=1.5) is not None
    assert trigger_failed_continuation(bars, "buy", body_ratio=0.45, max_body_ratio=0.30, atr=5.0, max_risk_atr=1.5) is None


def test_tight_invalidation_boundary() -> None:
    bars = [_bar(0, 100, 102, 99, 101)]
    assert trigger_tight_invalidation(bars, "buy", invalidation_price=99.5, atr=2.0, max_risk_atr=1.5) is not None
    assert trigger_tight_invalidation(bars, "buy", invalidation_price=95.0, atr=2.0, max_risk_atr=1.5) is None
    assert trigger_tight_invalidation(bars, "buy", invalidation_price=102.0, atr=2.0, max_risk_atr=1.5) is None


def test_first_directional_and_momentum_confirm_use_raw_close() -> None:
    bars = [_bar(0, 100, 101, 99, 100), _bar(1, 100, 103, 99.5, 102.5)]
    candle = SimpleNamespace(
        valid=True,
        direction=1,
        body_ratio=0.60,
        momentum=0.50,
        ha_bars=(SimpleNamespace(direction=-1, close=999.0), SimpleNamespace(direction=1, close=888.0)),
    )
    h1 = trigger_first_directional(bars, "buy", candle, 0.45, invalidation_price=99.0, atr=5.0, max_risk_atr=1.5)
    assert h1 is not None and h1.trigger_price == 102.5  # raw close, NOT HA close 888.0
    h2 = trigger_momentum_confirm(bars, "buy", candle, 0.35, invalidation_price=99.0, atr=5.0, max_risk_atr=1.5)
    assert h2 is not None and h2.trigger_price == 102.5
    assert trigger_momentum_confirm(bars, "buy", candle, 0.80, invalidation_price=99.0, atr=5.0, max_risk_atr=1.5) is None


def test_box_break_retest_pos_and_neg() -> None:
    box = [_bar(i, 100, 101, 99, 100) for i in range(6)]
    brk = _bar(6, 100, 103, 100, 102.5)
    retest = _bar(7, 102.5, 103.5, 101.0, 102.0)
    hit = trigger_box_break_retest(box + [brk, retest], "buy", lookback=6, box_max_atr=2.5, retest_tolerance_atr=0.5, atr=2.0, max_risk_atr=2.0)
    assert hit is not None and hit.trigger_type == "box_break_retest"
    bad_retest = _bar(7, 102.5, 103.0, 99.0, 100.0)
    assert trigger_box_break_retest(box + [brk, bad_retest], "buy", lookback=6, box_max_atr=2.5, retest_tolerance_atr=0.5, atr=2.0, max_risk_atr=2.0) is None


def test_session_open_requires_spread_when_configured() -> None:
    sess = (Session("crypto_24_7", 1, 7, time(0, 0), time(23, 59), continuous=True, reset_time=time(0, 0), timezone="UTC"),)
    bars = [_bar(0, 100, 101, 99, 100.5), _bar(1, 100.5, 102, 100, 101.5)]
    # Missing spread fails closed
    assert trigger_session_open(bars, "buy", sess, timezone.utc, window_bars=3, spread_price=None, max_spread_atr=0.15, atr=5.0, max_risk_atr=1.5, invalidation_price=99.0, require_spread=True) is None
    # Normal spread triggers
    assert trigger_session_open(bars, "buy", sess, timezone.utc, window_bars=3, spread_price=0.2, max_spread_atr=0.15, atr=5.0, max_risk_atr=1.5, invalidation_price=99.0, require_spread=True) is not None
    # Wide spread blocked
    assert trigger_session_open(bars, "buy", sess, timezone.utc, window_bars=3, spread_price=2.0, max_spread_atr=0.15, atr=5.0, max_risk_atr=1.5, invalidation_price=99.0, require_spread=True) is None
