"""T06 Location: Fibonacci math, zones, adaptive width, invalidation."""

from __future__ import annotations

from dataclasses import replace

import pytest

from saridpol_vista.core.engines import location, structure
from saridpol_vista.core.indicators.series import atr_series

UP_LEG = [
    112, 111, 110, 109, 108, 107, 106, 105, 104,
    105, 106, 107, 108, 109, 110, 111, 112, 111, 110, 109, 108,
]
DOWN_LEG = [
    100, 101, 102, 103, 104, 105, 106, 107, 108, 107, 106, 105, 104, 103, 102, 101, 100,
    101, 102, 103,
]


def build(make_closes, make_context, app_config, closes):
    bars = make_closes(closes)
    context = make_context(bars)
    structured = structure.evaluate(context, app_config.structure, app_config.indicators)
    return bars, context, structured


def test_fibonacci_math_for_an_up_leg():
    start, end = 104.0, 112.0
    assert location.fib_retracement(start, end, 0.382) == pytest.approx(108.944)
    assert location.fib_retracement(start, end, 0.5) == pytest.approx(108.0)
    assert location.fib_retracement(start, end, 0.618) == pytest.approx(107.056)
    assert location.fib_retracement(start, end, 0.786) == pytest.approx(105.712)
    assert location.fib_extension(start, end, 1.272) == pytest.approx(114.176)
    assert location.fib_extension(start, end, 1.618) == pytest.approx(116.944)


def test_fibonacci_math_for_a_down_leg():
    start, end = 108.0, 100.0
    assert location.fib_retracement(start, end, 0.382) == pytest.approx(103.056)
    assert location.fib_retracement(start, end, 0.5) == pytest.approx(104.0)
    assert location.fib_extension(start, end, 1.272) == pytest.approx(97.824)
    assert location.fib_extension(start, end, 1.618) == pytest.approx(95.056)


def test_zones_from_a_confirmed_up_leg(make_closes, make_context, app_config):
    bars, context, structured = build(make_closes, make_context, app_config, UP_LEG)
    confirmed = replace(structured, state="STRUCTURE_CONFIRMED")

    result = location.evaluate(context, confirmed, app_config.location, app_config.indicators)

    assert result.valid is True
    assert result.direction == "up"
    assert result.source_structure_id is not None
    centers = {
        zone.ratio: round((zone.lower_price + zone.upper_price) / 2, 6)
        for zone in result.zones
        if zone.zone_type == "retracement"
    }
    assert centers[0.5] == pytest.approx(108.0, abs=1e-4)
    high = next(swing for swing in confirmed.swings if swing.kind == "high")
    low = next(swing for swing in confirmed.swings if swing.kind == "low")
    extensions = {
        zone.ratio: round((zone.lower_price + zone.upper_price) / 2, 6)
        for zone in result.zones
        if zone.zone_type == "extension"
    }
    expected_extension = high.price + 0.618 * (high.price - low.price)
    assert extensions[1.618] == pytest.approx(expected_extension, abs=1e-4)
    assert extensions[1.618] > high.price
    assert {zone.zone_type for zone in result.zones} >= {
        "retracement",
        "extension",
        "pullback",
        "invalidation",
        "structure",
    }
    assert all(zone.active for zone in result.zones)
    assert all(zone.invalidation_condition for zone in result.zones)
    assert result.price_in_zone is True
    assert result.nearest_zone_id is not None


def test_zone_width_respects_the_cap(make_closes, make_context, app_config):
    bars, context, structured = build(make_closes, make_context, app_config, UP_LEG)
    confirmed = replace(structured, state="STRUCTURE_CONFIRMED")
    result = location.evaluate(context, confirmed, app_config.location, app_config.indicators)

    atr = atr_series(bars, app_config.indicators.atr_period)[-1]
    assert atr is not None
    maximum = 2.0 * app_config.location.zone_width_max_atr * atr
    for zone in result.zones:
        assert zone.upper_price - zone.lower_price <= maximum + 1e-9


def test_down_leg_zones(make_closes, make_context, app_config):
    _, context, structured = build(make_closes, make_context, app_config, DOWN_LEG)
    confirmed = replace(structured, state="STRUCTURE_CONFIRMED")

    result = location.evaluate(context, confirmed, app_config.location, app_config.indicators)

    assert result.valid is True
    assert result.direction == "down"
    high = next(swing for swing in confirmed.swings if swing.kind == "high")
    low = next(swing for swing in confirmed.swings if swing.kind == "low")
    centers = {
        zone.ratio: round((zone.lower_price + zone.upper_price) / 2, 5)
        for zone in result.zones
        if zone.zone_type == "retracement"
    }
    expected = low.price + 0.382 * (high.price - low.price)
    assert centers[0.382] == pytest.approx(expected, abs=1e-3)
    assert "above" in result.invalidation_rule


def test_unconfirmed_structure_creates_no_active_zone(make_closes, make_context, app_config):
    _, context, structured = build(make_closes, make_context, app_config, UP_LEG)
    assert structured.state == "UNCONFIRMED"

    result = location.evaluate(context, structured, app_config.location, app_config.indicators)

    assert result.valid is False
    assert result.zones == ()
    assert result.reasons[0].code == "LOCATION_STRUCTURE_UNCONFIRMED"
    assert result.reasons[0].severity == "block"


def test_zone_invalidation_when_price_crosses_the_anchor(
    make_closes, make_context, app_config
):
    closes = UP_LEG + [107.0, 106.0, 104.0, 103.0]
    bars, context, structured = build(make_closes, make_context, app_config, closes)
    relaxed = replace(app_config.location, require_confirmed_structure=False)

    result = location.evaluate(context, structured, relaxed, app_config.indicators)

    assert result.valid is True
    assert result.zones
    assert all(zone.active is False for zone in result.zones)
    assert result.price_in_zone is False
    assert "LOCATION_ZONE_INVALIDATED" in {reason.code for reason in result.reasons}


def test_no_structure_is_blocked(make_closes, make_context, app_config):
    _, context, structured = build(make_closes, make_context, app_config, [100.0, 101.0])
    result = location.evaluate(context, structured, app_config.location, app_config.indicators)

    assert result.valid is False
    assert result.reasons[0].code in (
        "LOCATION_INSUFFICIENT_BARS",
        "LOCATION_NO_STRUCTURE",
    )
