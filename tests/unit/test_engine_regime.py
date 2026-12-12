"""T04 Market regime: trend, range, volatility expansion, abnormal, evidence."""

from __future__ import annotations

import math
from dataclasses import replace

import pytest

from saridpol_vista.core.engines import regime
from saridpol_vista.core.models import SpreadSnapshot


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
    blocks = [reason for reason in result.reasons if reason.severity == "block"]
    assert [reason.code for reason in blocks] == ["REGIME_ABNORMAL"]
    # Audit F-05: with no spread data the result now says so explicitly.
    assert result.spread_state == "missing"
    assert "REGIME_SPREAD_UNKNOWN" in {reason.code for reason in result.reasons}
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


# -- audit F-05: spread anomaly detection ----------------------------------


def calm_series() -> list[float]:
    return [100.0 + 0.2 * index for index in range(60)]


def spread_history(count: int = 40, value: float = 0.4) -> tuple[float, ...]:
    return tuple([value] * count)


def test_normal_spread_is_reported_as_normal(make_closes, make_context, app_config):
    spread = SpreadSnapshot(current=0.4, history=spread_history())
    result = regime.evaluate(
        make_context(make_closes(calm_series()), spread=spread),
        app_config.regime,
        app_config.indicators,
    )

    assert result.spread_state == "normal"
    assert result.spread_ratio == pytest.approx(1.0)
    assert result.spread_median == pytest.approx(0.4)
    assert "REGIME_SPREAD_NORMAL" in {reason.code for reason in result.reasons}
    assert result.regime != "abnormal"


def test_spread_spike_blocks_setups(make_closes, make_context, app_config):
    spread = SpreadSnapshot(current=4.0, history=spread_history())
    result = regime.evaluate(
        make_context(make_closes(calm_series()), spread=spread),
        app_config.regime,
        app_config.indicators,
    )

    assert result.spread_state == "abnormal"
    assert result.spread_ratio == pytest.approx(10.0)
    assert result.regime == "abnormal"
    assert result.valid is False
    blocks = [reason for reason in result.reasons if reason.severity == "block"]
    assert [reason.code for reason in blocks] == ["REGIME_ABNORMAL_SPREAD"]
    # Independent from the ATR classification: volatility itself is normal.
    assert result.volatility_state == "normal"
    assert "REGIME_ABNORMAL" not in {reason.code for reason in result.reasons}


def test_missing_spread_is_never_normal(make_closes, make_context, app_config):
    spread = SpreadSnapshot(current=None, history=spread_history())
    result = regime.evaluate(
        make_context(make_closes(calm_series()), spread=spread),
        app_config.regime,
        app_config.indicators,
    )

    assert result.spread_state == "missing"
    assert result.spread_ratio is None
    warning = [r for r in result.reasons if r.code == "REGIME_SPREAD_UNKNOWN"]
    assert warning and warning[0].severity == "warn"
    assert "REGIME_SPREAD_NORMAL" not in {reason.code for reason in result.reasons}
    assert result.regime == "trend_up"


def test_absent_spread_context_is_missing(make_closes, make_context, app_config):
    result = regime.evaluate(
        make_context(make_closes(calm_series())), app_config.regime, app_config.indicators
    )

    assert result.spread_state == "missing"
    assert result.spread_median is None


def test_spread_recovery_returns_to_normal(make_closes, make_context, app_config):
    spread = SpreadSnapshot(current=0.45, history=spread_history() + (4.0,))
    result = regime.evaluate(
        make_context(make_closes(calm_series()), spread=spread),
        app_config.regime,
        app_config.indicators,
    )

    assert result.spread_state == "normal"
    assert result.regime != "abnormal"
    assert result.valid is True


def test_short_spread_baseline_gives_no_verdict(make_closes, make_context, app_config):
    spread = SpreadSnapshot(current=0.4, history=(0.4, 0.4, 0.4))
    result = regime.evaluate(
        make_context(make_closes(calm_series()), spread=spread),
        app_config.regime,
        app_config.indicators,
    )

    assert result.spread_state == "no_baseline"
    assert result.spread_ratio is None
    assert "REGIME_SPREAD_BASELINE_SHORT" in {reason.code for reason in result.reasons}
    assert result.regime != "abnormal"


def test_spread_baseline_window_is_documented_and_used(make_closes, make_context, app_config):
    history = tuple([1.0] * 40) + tuple([10.0] * 20)
    spread = SpreadSnapshot(current=10.5, history=history)
    bars = make_closes(calm_series())

    wide = regime.evaluate(make_context(bars, spread=spread), app_config.regime, app_config.indicators)
    narrow_cfg = replace(app_config.regime, spread_baseline_bars=20)
    narrow = regime.evaluate(make_context(bars, spread=spread), narrow_cfg, app_config.indicators)

    assert wide.spread_state == "abnormal"  # median over 60 samples = 1.0
    assert wide.spread_median == pytest.approx(1.0)
    assert narrow.spread_state == "normal"  # median over the last 20 = 10.0
    assert narrow.spread_median == pytest.approx(10.0)


def test_atr_anomaly_and_spread_anomaly_are_separate(make_closes, make_bar, make_context, app_config):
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
    spread = SpreadSnapshot(current=0.4, history=spread_history())

    result = regime.evaluate(
        make_context(bars, spread=spread), app_config.regime, app_config.indicators
    )

    blocks = [reason.code for reason in result.reasons if reason.severity == "block"]
    assert blocks == ["REGIME_ABNORMAL"]
    assert result.spread_state == "normal"


# -- EMA 200 macro trend ---------------------------------------------------


def test_ema200_sets_the_macro_trend(make_closes, make_context, app_config):
    closes = [100.0 + 0.5 * index for index in range(260)]
    result = regime.evaluate(
        make_context(make_closes(closes)), app_config.regime, app_config.indicators
    )

    assert result.macro_trend == "up"
    assert result.macro_ema is not None
    assert result.macro_ema < closes[-1]
    assert result.regime == "trend_up"
    assert any("EMA200" in condition for condition in result.invalidation_conditions)


def test_macro_trend_is_unknown_before_ema200_has_enough_bars(
    make_closes, make_context, app_config
):
    result = regime.evaluate(
        make_context(make_closes(uptrend())), app_config.regime, app_config.indicators
    )

    assert result.macro_trend == "unknown"
    assert result.macro_ema is None
    assert result.regime == "trend_up"


def test_macro_conflict_rule():
    assert regime.macro_conflict("up", "down") is True
    assert regime.macro_conflict("down", "up") is True
    assert regime.macro_conflict("up", "up") is False
    assert regime.macro_conflict("unknown", "up") is False
    assert regime.macro_conflict("up", "none") is False


def test_trend_against_macro_drops_to_transition(
    make_closes, make_context, app_config, monkeypatch
):
    # A natural fixture that is a strong short-term trend against a known macro
    # trend is expensive to build, so this test patches the documented rule and
    # checks the wiring end to end.
    monkeypatch.setattr(regime, "macro_conflict", lambda macro, direction: True)
    result = regime.evaluate(
        make_context(make_closes(uptrend())), app_config.regime, app_config.indicators
    )

    assert result.regime == "transition"
    assert result.trend_direction == "none"
    assert result.valid is True
    assert result.trend_strength >= 50  # the evidence is still reported
    warning = [r for r in result.reasons if r.code == "REGIME_TREND_AGAINST_MACRO"]
    assert warning and warning[0].severity == "warn"
