"""Engine 02 Market Value: VWAP, VAS states, migration and limits."""

from __future__ import annotations

from dataclasses import replace

import pytest

from saridpol_vista.core.engines import value
from saridpol_vista.data.symbols import load_symbol_spec
from tests.conftest import ROOT


def accepted_series() -> list[float]:
    return [100.0] * 30 + [100.2] * 30


def test_price_accepted_above_value(make_closes, make_context, app_config):
    result = value.evaluate(
        make_context(make_closes(accepted_series())), app_config.value, app_config.indicators
    )

    assert result.valid is True
    assert result.state == "accepted_above"
    assert result.vas > 0.55
    assert result.bars_above > 0
    assert result.bars_below == 0
    assert result.distance_atr > 0
    assert result.migration == "flat"
    assert result.reference_vwap is not None
    assert result.anchored_vwap is not None
    assert len(result.value_zones) == 2
    codes = {reason.code for reason in result.reasons}
    assert "VALUE_ACCEPTED_ABOVE" in codes
    assert "VALUE_NO_SESSIONS_DAY_RESET" in codes


def test_price_accepted_below_value(make_closes, make_context, app_config):
    closes = [130.0 - 0.5 * index for index in range(60)]
    result = value.evaluate(
        make_context(make_closes(closes)), app_config.value, app_config.indicators
    )

    assert result.state == "accepted_below"
    assert result.vas < -0.55
    assert result.bars_below > 0
    assert result.migration == "falling"
    assert "VALUE_ACCEPTED_BELOW" in {reason.code for reason in result.reasons}


def test_flat_market_is_balanced(make_closes, make_context, app_config):
    result = value.evaluate(
        make_context(make_closes([100.0] * 60)), app_config.value, app_config.indicators
    )

    assert result.valid is True
    assert result.state == "balanced"
    assert abs(result.vas) <= app_config.value.balanced_band
    assert result.migration == "flat"
    assert "VALUE_BALANCED" in {reason.code for reason in result.reasons}


def test_stretched_price_is_rejected(make_closes, make_context, app_config):
    strict = replace(app_config.value, accept_threshold=0.90, balanced_band=0.05)
    result = value.evaluate(
        make_context(make_closes(accepted_series())), strict, app_config.indicators
    )

    assert result.state == "rejected_above"
    assert 0.0 < result.vas < 0.90
    rejected = [reason for reason in result.reasons if reason.code == "VALUE_REJECTED_ABOVE"]
    assert rejected and rejected[0].severity == "warn"


def test_vas_is_bounded_and_migration_rises(make_closes, make_context, app_config):
    closes = [100.0 + 0.5 * index for index in range(60)]
    result = value.evaluate(
        make_context(make_closes(closes)), app_config.value, app_config.indicators
    )

    assert -1.0 <= result.vas <= 1.0
    assert result.migration == "rising"
    assert "VALUE_MIGRATION_RISING" in {reason.code for reason in result.reasons}


def test_insufficient_bars_are_blocked(make_closes, make_context, app_config):
    result = value.evaluate(
        make_context(make_closes([100.0] * 5)), app_config.value, app_config.indicators
    )

    assert result.valid is False
    codes = {reason.code for reason in result.reasons}
    assert "VALUE_INSUFFICIENT_BARS" in codes
    assert result.reasons[-1].severity == "block"


def test_acceptance_and_directional_bias_are_separate(make_closes, make_context, app_config):
    above = value.evaluate(
        make_context(make_closes(accepted_series())), app_config.value, app_config.indicators
    )
    closes = [130.0 - 0.5 * index for index in range(60)]
    below = value.evaluate(
        make_context(make_closes(closes)), app_config.value, app_config.indicators
    )

    assert above.acceptance == pytest.approx(above.vas)
    assert above.directional_bias == "above"
    assert below.directional_bias == "below"
    assert below.acceptance > 0.55
    assert below.vas < -0.55, "VAS keeps the direction, acceptance does not"
    assert 0.0 <= below.acceptance <= 1.0


def test_component_scores_and_normalized_weights_are_exposed(
    make_closes, make_context, app_config
):
    result = value.evaluate(
        make_context(make_closes(accepted_series())), app_config.value, app_config.indicators
    )

    names = [name for name, _ in result.component_scores]
    assert names == ["accept", "distance", "slope", "continuity", "zone"]
    assert all(0.0 <= score <= 1.0 for _, score in result.component_scores)
    assert [name for name, _ in result.weights_applied] == names
    assert sum(weight for _, weight in result.weights_applied) == pytest.approx(1.0)
    assert all(weight >= 0 for _, weight in result.weights_applied)


def test_invalid_weight_sets_are_rejected(make_closes, make_context, app_config):
    bars = make_closes(accepted_series())

    negative = replace(
        app_config.value, weights={"accept": -0.3, "distance": 0.2, "slope": 0.2, "continuity": 0.15, "zone": 0.15}
    )
    with pytest.raises(ValueError, match="must be >= 0"):
        value.evaluate(make_context(bars), negative, app_config.indicators)

    missing = replace(app_config.value, weights={"accept": 1.0})
    with pytest.raises(ValueError, match="missing"):
        value.evaluate(make_context(bars), missing, app_config.indicators)

    zero = replace(
        app_config.value, weights={"accept": 0.0, "distance": 0.0, "slope": 0.0, "continuity": 0.0, "zone": 0.0}
    )
    with pytest.raises(ValueError, match="sum"):
        value.evaluate(make_context(bars), zero, app_config.indicators)


def test_uniform_weights_are_normalized(make_closes, make_context, app_config):
    uniform = replace(
        app_config.value,
        weights={"accept": 2.0, "distance": 2.0, "slope": 2.0, "continuity": 2.0, "zone": 2.0},
    )
    result = value.evaluate(
        make_context(make_closes(accepted_series())), uniform, app_config.indicators
    )

    assert all(weight == pytest.approx(0.2) for _, weight in result.weights_applied)
    assert -1.0 <= result.vas <= 1.0


def test_trend_scenario_is_accepted_above(make_closes, make_context, app_config):
    closes = [100.0 + 0.3 * index for index in range(60)]
    result = value.evaluate(
        make_context(make_closes(closes)), app_config.value, app_config.indicators
    )

    assert result.state == "accepted_above"
    assert result.acceptance > app_config.value.accept_threshold
    assert result.migration == "rising"
    assert result.distance_atr > 0


def test_range_scenario_is_balanced(make_closes, make_context, app_config):
    # Price sits at value and flips side repeatedly: high acceptance, no
    # directional edge, so it must not be reported as accepted (audit F-06).
    closes = [100.0, 100.15] * 30
    result = value.evaluate(
        make_context(make_closes(closes)), app_config.value, app_config.indicators
    )

    assert result.state == "balanced"
    assert "VALUE_BALANCED" in {reason.code for reason in result.reasons}
    assert abs(result.distance_atr) <= 0.5, "price sits inside the value band"
    assert result.acceptance > 0.5


def test_pullback_scenario_crosses_to_the_other_side(make_closes, make_context, app_config):
    closes = [100.0 + 0.3 * index for index in range(40)] + [
        111.7 - 0.25 * index for index in range(30)
    ]
    result = value.evaluate(
        make_context(make_closes(closes)), app_config.value, app_config.indicators
    )

    assert result.directional_bias == "below"
    assert result.vas < 0
    assert result.acceptance == pytest.approx(abs(result.vas))
    assert result.state in ("balanced", "accepted_below", "rejected_below")


def test_value_rejection_scenario_is_stretched_and_warned(
    make_closes, make_context, app_config
):
    closes = [100.0] * 45 + [100.0 + 2.5 * index for index in range(1, 8)]
    result = value.evaluate(
        make_context(make_closes(closes)), app_config.value, app_config.indicators
    )

    assert result.state == "rejected_above"
    assert result.distance_atr > app_config.value.distance_cap_atr
    assert result.vas < app_config.value.accept_threshold
    rejected = [reason for reason in result.reasons if reason.code == "VALUE_REJECTED_ABOVE"]
    assert rejected and rejected[0].severity == "warn"


def test_session_vwap_uses_the_symbol_sessions(make_closes, make_context, app_config):
    spec = load_symbol_spec(ROOT / "configs" / "symbols" / "BTCUSD.yaml")
    result = value.evaluate(
        make_context(make_closes(accepted_series()), sessions=spec.sessions, spec=spec),
        app_config.value,
        app_config.indicators,
    )

    assert result.valid is True
    assert "VALUE_NO_SESSIONS_DAY_RESET" not in {reason.code for reason in result.reasons}
    assert result.reference_vwap is not None
