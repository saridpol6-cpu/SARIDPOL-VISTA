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
