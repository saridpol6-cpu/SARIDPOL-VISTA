"""Engine 05 Candle & Momentum: features, limits and closed-bar safety."""

from __future__ import annotations

import math

import pytest

from saridpol_vista.core.engines import candle


def uptrend(count: int = 60) -> list[float]:
    return [100.0 + 0.5 * index for index in range(count)]


def test_features_on_a_bullish_series(make_closes, make_context, app_config):
    bars = make_closes(uptrend())
    result = candle.evaluate(make_context(bars), app_config.candle, app_config.indicators)

    assert result.valid is True
    assert result.direction == 1
    assert result.consecutive_count >= 55
    assert result.persistence == pytest.approx(1.0)
    assert 0.0 < result.momentum <= 1.0
    assert 0.0 <= result.body_ratio <= 1.0
    assert 0.0 <= result.upper_wick_ratio <= 1.0
    assert 0.0 <= result.lower_wick_ratio <= 1.0
    assert math.isfinite(result.body_change)
    assert len(result.ha_bars) == len(bars)
    assert "CANDLE_BULLISH" in {reason.code for reason in result.reasons}


def test_bearish_series(make_closes, make_context, app_config):
    bars = make_closes([140.0 - 0.5 * index for index in range(60)])
    result = candle.evaluate(make_context(bars), app_config.candle, app_config.indicators)

    assert result.valid is True
    assert result.direction == -1
    assert result.momentum < 0
    assert "CANDLE_BEARISH" in {reason.code for reason in result.reasons}


def test_short_series_is_blocked(make_closes, make_context, app_config):
    one_bar = make_closes([100.0])
    blocked = candle.evaluate(make_context(one_bar), app_config.candle, app_config.indicators)
    assert blocked.valid is False
    assert [reason.severity for reason in blocked.reasons] == ["block"]
    assert blocked.reasons[0].code == "CANDLE_INSUFFICIENT_BARS"
    assert blocked.momentum is None

    short = make_closes(uptrend(8))
    not_ready = candle.evaluate(make_context(short), app_config.candle, app_config.indicators)
    assert not_ready.valid is False
    assert not_ready.reasons[0].code == "CANDLE_ATR_NOT_READY"


def test_result_never_exposes_a_fill_price(make_closes, make_context, app_config):
    bars = make_closes(uptrend())
    result = candle.evaluate(make_context(bars), app_config.candle, app_config.indicators)

    for forbidden in ("entry_price", "fill_price", "stop_price", "target_price"):
        assert not hasattr(result, forbidden)
    assert "Heikin-Ashi" in result.reasons[0].text_en


def test_no_look_ahead_when_a_new_bar_exists(make_closes, make_context, app_config):
    bars = make_closes(uptrend())
    early = make_context(bars, decision_time=bars[-2].close_time)
    result = candle.evaluate(early, app_config.candle, app_config.indicators)

    assert len(result.ha_bars) == len(bars) - 1
    assert all(bar.available_time <= early.decision_time for bar in bars[:-1])


def test_two_calls_are_equal(make_closes, make_context, app_config):
    bars = make_closes(uptrend())
    context = make_context(bars)
    first = candle.evaluate(context, app_config.candle, app_config.indicators)
    second = candle.evaluate(context, app_config.candle, app_config.indicators)
    assert first == second
