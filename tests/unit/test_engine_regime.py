"""T04 Market regime: trend, range, volatility expansion, abnormal, evidence."""

from __future__ import annotations

import math
from dataclasses import replace

import pytest

from saridpol_vista.core.engines import regime


def uptrend(count: int = 60) -> list[float]:
    return [100.0 + 0.5 * index for index in range(count)]


def range_series(count: int = 120) -> list[float]:
    return [100.0 + 5.0 * math.sin(2 * math.pi * index / 20) for index in range(count)]


def test_trend_up_needs_three_agreeing_families(make_closes, make_context, app_config):
    result = regime.evaluate(
        make_context(make_closes(uptrend())), app_config.regime, app_config.indicators
    )

    assert result.valid is True
    assert result.regime == "trend_up"
    assert result.trend_direction == "up"
    assert result.trend_strength >= 50
    assert len(result.evidence) == 4
    assert sum(1 for item in result.evidence if item.agrees) >= 3
    assert result.confidence > 0
    assert result.invalidation_conditions
    assert "REGIME_TREND_UP" in {reason.code for reason in result.reasons}


def test_trend_down(make_closes, make_context, app_config):
    closes = [140.0 - 0.5 * index for index in range(60)]
    result = regime.evaluate(
        make_context(make_closes(closes)), app_config.regime, app_config.indicators
    )

    assert result.regime == "trend_down"
    assert result.trend_direction == "down"
    assert result.trend_strength >= 50


def test_range_market(make_closes, make_context, app_config):
    result = regime.evaluate(
        make_context(make_closes(range_series())), app_config.regime, app_config.indicators
    )

    assert result.valid is True
    assert result.regime == "range"
    assert result.trend_direction == "none"
    assert "REGIME_RANGE" in {reason.code for reason in result.reasons}


def test_volatility_expansion_is_separate_from_range(make_closes, make_context, app_config):
    closes = [100.0] * 50 + [100.0, 106.0, 96.0, 108.0, 98.0, 110.0]
    result = regime.evaluate(
        make_context(make_closes(closes)), app_config.regime, app_config.indicators
    )

    assert result.regime == "volatility_expansion"
    assert result.trend_direction == "none"
    assert result.volatility_state in ("high", "extreme")
    assert "REGIME_VOLATILITY_EXPANSION" in {reason.code for reason in result.reasons}


def test_abnormal_market_blocks_setups(make_closes, make_bar, make_context, app_config):
    bars = make_closes([100.0] * 60)
    last = bars[-1]
    bars[-1] = make_bar(
        len(bars) - 1,
        o=100.0,
        h=180.0,
        l=20.0,
        c=100.0,
        close_time=last.close_time,
        available_time=last.available_time,
    )

    result = regime.evaluate(make_context(bars), app_config.regime, app_config.indicators)

    assert result.regime == "abnormal"
    assert result.valid is False
    assert [reason.severity for reason in result.reasons] == ["block"]
    assert result.reasons[0].code == "REGIME_ABNORMAL"
    assert result.trend_direction == "none"


def test_one_indicator_cannot_set_a_trend(make_closes, make_context, app_config):
    ema_only = replace(
        app_config.regime, weights={"ema": 1.0, "slope": 0.0, "struct": 0.0, "ha": 0.0}
    )
    result = regime.evaluate(
        make_context(make_closes(uptrend())), ema_only, app_config.indicators
    )

    assert result.regime != "trend_up"
    assert result.regime != "trend_down"
    assert sum(1 for item in result.evidence if item.agrees) == 1
    assert result.trend_strength == 100


def test_insufficient_bars_are_blocked(make_closes, make_context, app_config):
    result = regime.evaluate(
        make_context(make_closes(uptrend(20))), app_config.regime, app_config.indicators
    )

    assert result.valid is False
    assert result.reasons[0].severity == "block"
    assert result.reasons[0].code == "REGIME_INSUFFICIENT_BARS"


def test_two_calls_are_equal(make_closes, make_context, app_config):
    context = make_context(make_closes(uptrend()))
    first = regime.evaluate(context, app_config.regime, app_config.indicators)
    second = regime.evaluate(context, app_config.regime, app_config.indicators)
    assert first == second
