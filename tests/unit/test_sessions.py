"""Session lookup and VWAP reset modes."""

from __future__ import annotations

from datetime import date, datetime, time

import pytest

from saridpol_vista.core.indicators.sessions import session_key
from saridpol_vista.core.indicators.vwap import SessionVWAP, vwap_slope_atr
from saridpol_vista.data.models import Session
from tests.conftest import BKK


def at(hour: int, minute: int = 0, day: int = 1) -> datetime:
    return datetime(2024, 1, day, hour, minute, tzinfo=BKK)


def test_overnight_session_keeps_one_key_across_midnight():
    sessions = (Session("late", 1, 5, time(22, 0), time(2, 0)),)

    assert session_key(at(23), sessions, BKK) == ("late", date(2024, 1, 1))
    assert session_key(at(1, 30, day=2), sessions, BKK) == ("late", date(2024, 1, 1))
    assert session_key(at(3), sessions, BKK) is None


def test_moment_outside_every_session_has_no_key():
    sessions = (Session("main", 1, 5, time(7, 0), time(23, 59)),)
    assert session_key(at(6), sessions, BKK) is None
    assert session_key(at(8), sessions, BKK) == ("main", date(2024, 1, 1))


def test_day_reset_mode(make_bar):
    calc = SessionVWAP((), tz=BKK, reset="day")
    first = make_bar(
        open_time=datetime(2024, 1, 1, 23, 55, tzinfo=BKK),
        o=100.0,
        h=101.0,
        l=99.0,
        c=100.0,
    )
    second = make_bar(
        open_time=datetime(2024, 1, 2, 0, 0, tzinfo=BKK),
        o=110.0,
        h=111.0,
        l=109.0,
        c=110.0,
    )
    assert calc.update(first).value == pytest.approx(100.0)
    point = calc.update(second)
    assert point.value == pytest.approx(110.0)
    assert point.bars == 1


def test_no_reset_mode(make_bar):
    calc = SessionVWAP((), tz=BKK, reset="none")
    first = make_bar(
        open_time=datetime(2024, 1, 1, 23, 55, tzinfo=BKK),
        o=100.0,
        h=101.0,
        l=99.0,
        c=100.0,
    )
    second = make_bar(
        open_time=datetime(2024, 1, 2, 0, 0, tzinfo=BKK),
        o=110.0,
        h=111.0,
        l=109.0,
        c=110.0,
    )
    calc.update(first)
    point = calc.update(second)
    assert point.bars == 2
    assert point.value == pytest.approx(105.0)

    with pytest.raises(ValueError, match="reset"):
        SessionVWAP((), tz=BKK, reset="weekly")


def test_slope_input_guard():
    with pytest.raises(ValueError, match="lookback"):
        vwap_slope_atr([], [], lookback=0)
    with pytest.raises(ValueError, match="aligned"):
        vwap_slope_atr([None], [], lookback=1)
