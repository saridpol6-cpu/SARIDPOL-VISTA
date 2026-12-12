"""Audit F-01: crypto 24/7 sessions and their daily reset.

The crypto profile must keep one running session across weekends and reset once
per day at an explicit timezone. Exchange sessions must keep their old
behaviour: no key outside the window.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, time

import pytest

from saridpol_vista.core.engines import value
from saridpol_vista.core.indicators.sessions import session_key
from saridpol_vista.core.indicators.vwap import SessionVWAP, vwap_slope_atr
from saridpol_vista.data.models import Session
from saridpol_vista.data.symbols import load_symbol_spec
from tests.conftest import BKK, ROOT

UTC = __import__("datetime").timezone.utc

CRYPTO = (
    Session(
        "crypto_24_7",
        1,
        7,
        time(0, 0),
        time(23, 59),
        continuous=True,
        reset_time=time(0, 0),
        timezone="UTC",
    ),
)
EXCHANGE = (Session("main", 1, 5, time(7, 0), time(23, 59)),)


def utc(year: int, month: int, day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=UTC)


def test_crypto_session_covers_every_weekday():
    # 2024-01-01 is a Monday; 2024-01-06/07 are the weekend.
    monday = session_key(utc(2024, 1, 1, 12), CRYPTO, BKK)
    saturday = session_key(utc(2024, 1, 6, 12), CRYPTO, BKK)
    sunday = session_key(utc(2024, 1, 7, 12), CRYPTO, BKK)

    assert monday == ("crypto_24_7", date(2024, 1, 1))
    assert saturday == ("crypto_24_7", date(2024, 1, 6))
    assert sunday == ("crypto_24_7", date(2024, 1, 7))


def test_exchange_session_still_closes_on_the_weekend():
    assert session_key(utc(2024, 1, 5, 12), EXCHANGE, BKK) == ("main", date(2024, 1, 5))
    assert session_key(utc(2024, 1, 6, 12), EXCHANGE, BKK) is None
    assert session_key(utc(2024, 1, 7, 12), EXCHANGE, BKK) is None


def test_crypto_key_changes_at_the_utc_midnight_reset():
    before = session_key(utc(2024, 1, 2, 23, 55), CRYPTO, BKK)
    after = session_key(utc(2024, 1, 3, 0, 5), CRYPTO, BKK)

    assert before == ("crypto_24_7", date(2024, 1, 2))
    assert after == ("crypto_24_7", date(2024, 1, 3))


def test_crypto_daily_reset_uses_the_declared_timezone_not_the_project_one():
    # 2024-01-02 00:05 UTC is 07:05 in Asia/Bangkok, so a project-timezone reset
    # would give the same date as 23:55 UTC. The UTC reset must separate them.
    assert session_key(utc(2024, 1, 2, 23, 55), CRYPTO, BKK)[1] == date(2024, 1, 2)
    assert session_key(utc(2024, 1, 3, 0, 5), CRYPTO, BKK)[1] == date(2024, 1, 3)


def test_non_midnight_reset_moves_the_day_boundary():
    shifted = (replace(CRYPTO[0], reset_time=time(7, 0)),)

    assert session_key(utc(2024, 1, 2, 6, 55), shifted, BKK) == ("crypto_24_7", date(2024, 1, 1))
    assert session_key(utc(2024, 1, 2, 7, 5), shifted, BKK) == ("crypto_24_7", date(2024, 1, 2))


def test_continuous_session_must_cover_every_day():
    with pytest.raises(Exception, match="continuous"):
        Session("bad", 1, 5, time(0, 0), time(23, 59), continuous=True)


def test_session_vwap_never_gaps_on_a_weekend(make_bar):
    calc = SessionVWAP(CRYPTO, tz=BKK, reset="session")
    times = [
        utc(2024, 1, 5, 23, 55),  # Friday
        utc(2024, 1, 6, 0, 5),  # Saturday
        utc(2024, 1, 7, 12, 0),  # Sunday
        utc(2024, 1, 8, 0, 5),  # Monday, after the daily reset
    ]
    points = [
        calc.update(
            make_bar(
                open_time=moment, o=100.0 + index, h=101.0 + index, l=99.0 + index,
                c=100.0 + index,
            )
        )
        for index, moment in enumerate(times)
    ]

    assert all(point is not None for point in points), "a weekend must not close a 24/7 session"
    assert points[0].session_key[1] == date(2024, 1, 5)
    assert points[1].session_key[1] == date(2024, 1, 6)
    assert points[2].session_key[1] == date(2024, 1, 7)
    assert points[3].bars == 1  # the UTC midnight reset starts a new day


def test_vwap_slope_is_only_none_at_the_daily_reset(make_bar):
    calc = SessionVWAP(CRYPTO, tz=BKK, reset="session")
    moments = [
        utc(2024, 1, 6, 23, 50),  # Saturday
        utc(2024, 1, 6, 23, 55),
        utc(2024, 1, 7, 0, 0),  # daily reset
        utc(2024, 1, 7, 0, 5),
    ]
    points = tuple(
        calc.update(
            make_bar(open_time=moment, o=100.0 + index, h=101.0 + index, l=99.0 + index, c=100.0 + index)
        )
        for index, moment in enumerate(moments)
    )
    slopes = vwap_slope_atr(points, [1.0] * len(points), lookback=1)

    assert slopes[1] is not None, "a weekend must not break the slope"
    assert slopes[2] is None, "a daily reset breaks the slope on purpose"
    assert slopes[3] is not None


def test_value_engine_accepts_continuous_btc_data(make_closes, make_context, app_config):
    spec = load_symbol_spec(ROOT / "configs" / "symbols" / "BTCUSD.yaml")
    bars = make_closes([100.0 + 0.05 * index for index in range(60)])
    context = make_context(bars, sessions=spec.sessions, spec=spec)

    result = value.evaluate(context, app_config.value, app_config.indicators)

    assert result.valid is True
    assert result.reference_vwap is not None
    codes = {reason.code for reason in result.reasons}
    assert "VALUE_NO_SESSIONS_DAY_RESET" not in codes
