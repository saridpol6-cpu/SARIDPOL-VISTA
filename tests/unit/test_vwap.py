"""T03 VWAP and AVWAP. Expected values are hand-computed."""

from __future__ import annotations

from datetime import datetime, time

import pytest

from saridpol_vista.core.indicators.vwap import (
    SessionVWAP,
    anchored_vwap,
    session_vwap,
    vwap_slope_atr,
)
from saridpol_vista.data.models import Session
from saridpol_vista.errors import DataIntegrityError
from tests.conftest import BKK

SESSIONS = (
    Session("early", 1, 5, time(0, 0), time(4, 59)),
    Session("main", 1, 5, time(7, 0), time(23, 59)),
)


def test_hand_computed_three_bar_example(make_bar):
    bars = [
        make_bar(0, o=100.0, h=102.0, l=98.0, c=100.0, volume=10.0),
        make_bar(1, o=101.0, h=104.0, l=100.0, c=102.0, volume=10.0),
        make_bar(2, o=103.0, h=106.0, l=102.0, c=104.0, volume=20.0),
    ]
    points = session_vwap(bars, SESSIONS, tz=BKK, reset="session")

    assert points[0].value == pytest.approx(100.0)
    assert points[1].value == pytest.approx(101.0)
    assert points[2].value == pytest.approx(102.5)
    assert points[2].volume == pytest.approx(40.0)
    assert points[2].bars == 3


def test_zero_volume_bars_are_skipped(make_bar):
    bars = [
        make_bar(0, o=100.0, h=102.0, l=98.0, c=100.0, volume=10.0),
        make_bar(1, o=101.0, h=104.0, l=100.0, c=102.0, volume=0.0),
        make_bar(2, o=103.0, h=106.0, l=102.0, c=104.0, volume=20.0),
    ]
    points = session_vwap(bars, SESSIONS, tz=BKK)

    assert points[1] == points[0]  # skipped, not zero-filled
    assert points[1].bars == 1
    assert points[2].value == pytest.approx(3080.0 / 30.0)
    assert points[2].volume == pytest.approx(30.0)


def test_session_reset_at_configured_start(make_bar):
    bars = [
        make_bar(open_time=datetime(2024, 1, 1, 4, 50, tzinfo=BKK), h=101.0, l=99.0, c=100.0, o=100.0),
        make_bar(open_time=datetime(2024, 1, 1, 4, 55, tzinfo=BKK), h=111.0, l=109.0, c=110.0, o=110.0),
        make_bar(open_time=datetime(2024, 1, 1, 7, 0, tzinfo=BKK), h=201.0, l=199.0, c=200.0, o=200.0),
    ]
    points = session_vwap(bars, SESSIONS, tz=BKK)

    assert points[0].session_key[0] == "early"
    assert points[1].value == pytest.approx(105.0)
    assert points[1].bars == 2
    assert points[2].session_key[0] == "main"
    assert points[2].value == pytest.approx(200.0)
    assert points[2].bars == 1


def test_bar_outside_every_session_publishes_nothing(make_bar):
    calc = SessionVWAP(SESSIONS, tz=BKK)
    inside = make_bar(
        open_time=datetime(2024, 1, 1, 4, 55, tzinfo=BKK), h=101.0, l=99.0, c=100.0, o=100.0
    )
    outside = make_bar(
        open_time=datetime(2024, 1, 1, 6, 0, tzinfo=BKK), h=101.0, l=99.0, c=100.0, o=100.0
    )
    assert calc.update(inside) is not None
    assert calc.update(outside) is None
    assert calc.last is None


def test_anchored_vwap_refuses_a_future_anchor(make_bar):
    bars = [
        make_bar(0, o=100.0, h=102.0, l=98.0, c=100.0),
        make_bar(1, o=101.0, h=104.0, l=100.0, c=102.0),
        make_bar(2, o=103.0, h=106.0, l=102.0, c=104.0),
    ]
    with pytest.raises(DataIntegrityError, match="not closed"):
        anchored_vwap(bars, bars[2], as_of=bars[1].close_time)


def test_anchored_vwap_is_dropped_when_anchor_is_invalidated(make_bar):
    bars = [make_bar(index, o=100.0 + index) for index in range(3)]
    assert anchored_vwap(bars, bars[0], as_of=bars[-1].close_time) is not None
    assert (
        anchored_vwap(
            bars,
            bars[0],
            as_of=bars[-1].close_time,
            invalidated_at=bars[1].close_time,
        )
        is None
    )


def test_anchored_vwap_hand_computed_and_bounded_by_as_of(make_bar):
    bars = [
        make_bar(0, o=100.0, h=102.0, l=98.0, c=100.0, volume=10.0),
        make_bar(1, o=101.0, h=104.0, l=100.0, c=102.0, volume=10.0),
        make_bar(2, o=103.0, h=106.0, l=102.0, c=104.0, volume=20.0),
    ]
    point = anchored_vwap(bars, 0, as_of=bars[2].close_time)
    assert point.value == pytest.approx(102.5)
    assert point.bars == 3

    early = anchored_vwap(bars, 0, as_of=bars[0].close_time)
    assert early.value == pytest.approx(100.0)
    assert early.bars == 1

    with pytest.raises(DataIntegrityError, match="outside the bar sequence"):
        anchored_vwap(bars, 9, as_of=bars[2].close_time)

    stranger = make_bar(5, o=100.0)
    with pytest.raises(DataIntegrityError, match="not in the bar sequence"):
        anchored_vwap(bars, stranger, as_of=bars[2].close_time)


def test_vwap_slope_does_not_cross_a_session_reset(make_bar):
    bars = [
        make_bar(open_time=datetime(2024, 1, 1, 4, 50, tzinfo=BKK), h=101.0, l=99.0, c=100.0, o=100.0),
        make_bar(open_time=datetime(2024, 1, 1, 4, 55, tzinfo=BKK), h=111.0, l=109.0, c=110.0, o=110.0),
        make_bar(open_time=datetime(2024, 1, 1, 7, 0, tzinfo=BKK), h=201.0, l=199.0, c=200.0, o=200.0),
    ]
    points = session_vwap(bars, SESSIONS, tz=BKK)
    slope = vwap_slope_atr(points, [1.0, 1.0, 1.0], lookback=1)
    assert slope[0] is None
    assert slope[1] == pytest.approx(5.0)
    assert slope[2] is None  # reset boundary
