"""Regression tests for the PHASE 2 audit remediation (F-01 to F-06).

These tests guard the cross-cutting rules: configuration validation, no
look-ahead in the location anchors, and deterministic, immutable outputs.
"""

from __future__ import annotations

from dataclasses import replace

import pytest
import yaml

from saridpol_vista.config import load_config
from saridpol_vista.config.loader import parse_config
from saridpol_vista.core.engines import location, structure
from saridpol_vista.data.symbols import load_symbol_spec, parse_symbol_spec
from saridpol_vista.errors import ConfigError
from tests.conftest import ROOT

UP_LEG = [
    112, 111, 110, 109, 108, 107, 106, 105, 104,
    105, 106, 107, 108, 109, 110, 111, 112, 111, 110, 109, 108,
]


def raw_config() -> dict:
    return yaml.safe_load((ROOT / "configs" / "default.yaml").read_text(encoding="utf-8"))


def test_negative_component_weight_is_rejected():
    raw = raw_config()
    raw["value"]["weights"]["zone"] = -0.15
    with pytest.raises(ConfigError, match="must be >= 0"):
        parse_config(raw)


def test_zero_total_weight_is_rejected():
    raw = raw_config()
    raw["regime"]["weights"] = {"ema": 0.0, "slope": 0.0, "struct": 0.0, "ha": 0.0}
    with pytest.raises(ConfigError, match="sum to more than zero"):
        parse_config(raw)


def test_spread_baseline_min_samples_must_fit_the_window():
    raw = raw_config()
    raw["regime"]["spread_baseline_min_samples"] = 100
    raw["regime"]["spread_baseline_bars"] = 60
    with pytest.raises(ConfigError, match="spread_baseline_min_samples"):
        parse_config(raw)


def test_reference_config_still_loads_and_hashes():
    cfg = load_config(ROOT / "configs" / "default.yaml")
    assert cfg.regime.spread_baseline_bars == 60
    assert cfg.regime.macro_trend_filter is True
    assert cfg.location.max_leg_age_bars == 200


def test_symbol_spec_rejects_an_unknown_session_key():
    raw = yaml.safe_load((ROOT / "configs" / "symbols" / "BTCUSD.yaml").read_text(encoding="utf-8"))
    raw["sessions"][0]["session_type"] = "crypto"
    with pytest.raises(ConfigError, match="unknown keys"):
        parse_symbol_spec(raw)


def test_continuous_session_must_cover_the_whole_week():
    raw = yaml.safe_load((ROOT / "configs" / "symbols" / "BTCUSD.yaml").read_text(encoding="utf-8"))
    raw["sessions"][0]["day_to"] = 5
    with pytest.raises(ConfigError, match="continuous"):
        parse_symbol_spec(raw)


def test_symbol_spec_declares_an_explicit_reset_timezone():
    spec = load_symbol_spec(ROOT / "configs" / "symbols" / "BTCUSD.yaml")
    session = spec.sessions[0]
    assert session.continuous is True
    assert session.timezone == "UTC"
    assert session.reset_time.strftime("%H:%M") == "00:00"


def test_location_zones_do_not_move_when_a_later_bar_arrives(
    make_closes, make_context, app_config
):
    bars = make_closes(UP_LEG)
    early_bars = bars[:19]
    early_context = make_context(early_bars)
    full_context = make_context(bars)

    early_structure = structure.evaluate(
        early_context, app_config.structure, app_config.indicators
    )
    full_structure = structure.evaluate(full_context, app_config.structure, app_config.indicators)
    assert early_structure.parent_leg is not None
    assert full_structure.parent_leg is not None
    assert early_structure.parent_leg.leg_id == full_structure.parent_leg.leg_id

    early = location.evaluate(
        early_context, early_structure, app_config.location, app_config.indicators
    )
    full = location.evaluate(
        full_context, full_structure, app_config.location, app_config.indicators
    )

    def centers(result):
        return {
            (zone.zone_type, zone.ratio): round(
                (zone.lower_price + zone.upper_price) / 2.0, 6
            )
            for zone in result.zones
        }

    assert centers(early) == centers(full)
    assert early.source_structure_id == full.source_structure_id
    assert early.decision_time < full.decision_time


def test_location_is_deterministic_and_keeps_its_inputs(make_closes, make_context, app_config):
    bars = make_closes(UP_LEG)
    context = make_context(bars)
    structured = structure.evaluate(context, app_config.structure, app_config.indicators)
    confirmed = replace(structured, state="STRUCTURE_CONFIRMED")
    snapshot = confirmed.parent_leg.leg_id

    first = location.evaluate(context, confirmed, app_config.location, app_config.indicators)
    second = location.evaluate(context, confirmed, app_config.location, app_config.indicators)

    assert first == second
    assert confirmed.parent_leg.leg_id == snapshot
    assert len(context.timeframes["entry"].closed_bars) == len(bars)


def test_future_bars_do_not_change_a_past_regime(
    make_closes, make_bar, make_context, app_config
):
    """A future bar must not change a past decision (no repaint).

    The decision time is fixed, so appending a bar that is not yet available
    must leave the engine output equal.
    """

    from saridpol_vista.core.engines import regime

    bars = make_closes([100.0 + 0.4 * index for index in range(60)])
    context = make_context(bars)
    extra = [
        make_bar(60 + index, o=200.0 + 10.0 * index, c=200.0 + 10.0 * index)
        for index in range(3)
    ]
    longer = make_context(bars + extra)

    first = regime.evaluate(context, app_config.regime, app_config.indicators)
    future = regime.evaluate(
        replace(longer, decision_time=context.decision_time),
        app_config.regime,
        app_config.indicators,
    )

    assert first.regime == future.regime
    assert first.trend_strength == future.trend_strength
    assert first.input_snapshot_id == future.input_snapshot_id
