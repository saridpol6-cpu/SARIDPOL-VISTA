"""T06 Location: Fibonacci math, zones, adaptive width, invalidation."""

from __future__ import annotations

import math
from dataclasses import replace
from datetime import timedelta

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
    leg = confirmed.parent_leg
    centers = {
        zone.ratio: round((zone.lower_price + zone.upper_price) / 2, 6)
        for zone in result.zones
        if zone.zone_type == "retracement"
    }
    assert centers[0.5] == pytest.approx(108.0, abs=1e-4)
    assert centers[0.382] == pytest.approx(
        location.fib_retracement(leg.start_price, leg.end_price, 0.382), abs=1e-4
    )
    extensions = {
        zone.ratio: round((zone.lower_price + zone.upper_price) / 2, 6)
        for zone in result.zones
        if zone.zone_type == "extension"
    }
    expected_extension = leg.end_price + 0.618 * (leg.end_price - leg.start_price)
    assert extensions[1.618] == pytest.approx(expected_extension, abs=1e-4)
    assert extensions[1.618] > leg.end_price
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
    leg = confirmed.parent_leg
    centers = {
        zone.ratio: round((zone.lower_price + zone.upper_price) / 2, 5)
        for zone in result.zones
        if zone.zone_type == "retracement"
    }
    expected = leg.end_price + 0.382 * (leg.start_price - leg.end_price)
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


# -- audit F-02: zone classification ---------------------------------------


def test_zone_roles_separate_entry_target_and_invalidation(
    make_closes, make_context, app_config
):
    _, context, structured = build(make_closes, make_context, app_config, UP_LEG)
    confirmed = replace(structured, state="STRUCTURE_CONFIRMED")

    result = location.evaluate(context, confirmed, app_config.location, app_config.indicators)

    roles = {zone.zone_type: zone.role for zone in result.zones}
    assert roles["retracement"] == "entry_candidate"
    assert roles["pullback"] == "entry_candidate"
    assert roles["extension"] == "target_projection"
    assert roles["invalidation"] == "invalidation_risk"
    assert roles["structure"] == "reference"
    assert {zone.zone_type for zone in result.entry_zones} == {"retracement", "pullback"}
    assert {zone.zone_type for zone in result.target_zones} == {"extension"}
    assert {zone.zone_type for zone in result.invalidation_zones} == {"invalidation"}
    # The fixture closes at 108, inside the 0.5 retracement zone.
    assert result.price_in_entry_zone is True
    assert result.entry_eligible is True


def test_price_inside_an_invalidation_zone_is_never_an_entry(
    make_closes, make_context, app_config
):
    closes = UP_LEG + [104.0, 103.7]
    _, context, structured = build(make_closes, make_context, app_config, closes)
    confirmed = replace(structured, state="STRUCTURE_CONFIRMED")

    result = location.evaluate(context, confirmed, app_config.location, app_config.indicators)

    assert result.price_in_invalidation_zone is True
    assert result.price_in_entry_zone is False
    assert result.price_in_zone is False, "an invalidation zone must not count as a price zone"
    assert result.entry_eligible is False
    assert "LOCATION_PRICE_IN_INVALIDATION_ZONE" in {reason.code for reason in result.reasons}
    assert all(zone.zone_type == "invalidation" for zone in result.invalidation_zones)


def test_entry_whitelist_rejects_an_unknown_zone_type():
    from saridpol_vista.core.models import Zone

    from datetime import datetime, timezone

    zone = Zone(
        zone_id="Z-X",
        zone_type="invalidation",
        ratio=None,
        upper_price=101.0,
        lower_price=99.0,
        source_structure_id="LEG-X",
        creation_timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc),
        invalidation_condition="close below 99",
        active=True,
        role="invalidation_risk",
    )

    assert location.price_in_types((zone,), 100.0, location.ENTRY_ZONE_TYPES) is False
    assert location.price_in_types((zone,), 100.0, location.INVALIDATION_ZONE_TYPES) is True
    assert location.price_in_role((zone,), 100.0, "entry_candidate") is False


# -- audit F-04: parent leg integrity -------------------------------------- 


def confirmed_structure(make_closes, make_context, app_config, closes=UP_LEG):
    bars, context, structured = build(make_closes, make_context, app_config, closes)
    structured = replace(structured, state="STRUCTURE_CONFIRMED")
    assert structured.parent_leg is not None
    return context, structured


def test_parent_leg_anchors_are_the_validated_swings(make_closes, make_context, app_config):
    context, structured = confirmed_structure(make_closes, make_context, app_config)
    leg = structured.parent_leg
    by_id = {swing.swing_id: swing for swing in structured.swings}

    assert leg.start_swing_id in by_id and leg.end_swing_id in by_id
    assert by_id[leg.start_swing_id].price == pytest.approx(leg.start_price)
    assert by_id[leg.end_swing_id].price == pytest.approx(leg.end_price)
    assert by_id[leg.start_swing_id].kind == "low"
    assert by_id[leg.end_swing_id].kind == "high"
    assert leg.confirmation_time <= context.decision_time

    result = location.evaluate(context, structured, app_config.location, app_config.indicators)
    assert result.source_structure_id == leg.leg_id
    assert result.direction == "up"


def test_parent_leg_with_unknown_swings_is_rejected(make_closes, make_context, app_config):
    context, structured = confirmed_structure(make_closes, make_context, app_config)
    bad = replace(structured, parent_leg=replace(structured.parent_leg, start_swing_id="SW-9999-L"))

    result = location.evaluate(context, bad, app_config.location, app_config.indicators)

    assert result.valid is False
    assert result.zones == ()
    assert result.reasons[0].code == "LOCATION_LEG_SWING_UNKNOWN"
    assert result.reasons[0].severity == "block"


def test_parent_leg_with_a_wrong_direction_is_rejected(make_closes, make_context, app_config):
    context, structured = confirmed_structure(make_closes, make_context, app_config)
    bad = replace(structured, parent_leg=replace(structured.parent_leg, direction="down"))

    result = location.evaluate(context, bad, app_config.location, app_config.indicators)

    assert result.valid is False
    assert result.reasons[0].code == "LOCATION_LEG_PRICE_ORDER_INVALID"


def test_parent_leg_confirmed_after_the_decision_time_is_rejected(
    make_closes, make_context, app_config
):
    context, structured = confirmed_structure(make_closes, make_context, app_config)
    bad = replace(
        structured,
        parent_leg=replace(
            structured.parent_leg,
            confirmation_time=context.decision_time + timedelta(minutes=1),
        ),
    )

    result = location.evaluate(context, bad, app_config.location, app_config.indicators)

    assert result.valid is False
    assert result.reasons[0].code == "LOCATION_LEG_NOT_CONFIRMED"


def test_stale_parent_leg_is_rejected(make_closes, make_context, app_config):
    context, structured = confirmed_structure(make_closes, make_context, app_config)
    strict = replace(app_config.location, max_leg_age_bars=1)

    result = location.evaluate(context, structured, strict, app_config.indicators)

    assert result.valid is False
    assert result.reasons[0].code == "LOCATION_LEG_STALE"
    assert "1" in result.reasons[0].text_en


def test_incomplete_leg_is_reported_as_no_parent_leg(make_closes, make_context, app_config):
    closes = [100.0 + 0.4 * index for index in range(30)]
    _, context, structured = build(make_closes, make_context, app_config, closes)
    assert structured.parent_leg is None
    relaxed = replace(app_config.location, require_confirmed_structure=False)

    result = location.evaluate(context, structured, relaxed, app_config.indicators)

    assert result.valid is False
    assert result.reasons[0].code == "LOCATION_NO_PARENT_LEG"


def test_sideways_swings_use_the_newest_pair_only(make_closes, make_context, app_config):
    closes = [100.0 + 5.0 * math.sin(2 * math.pi * index / 20) for index in range(120)]
    _, context, structured = build(make_closes, make_context, app_config, closes)
    leg = structured.parent_leg
    assert leg is not None

    by_id = {swing.swing_id: swing for swing in structured.swings}
    latest_high = next(swing for swing in reversed(structured.swings) if swing.kind == "high")
    latest_low = next(swing for swing in reversed(structured.swings) if swing.kind == "low")

    assert {leg.start_swing_id, leg.end_swing_id} <= set(by_id)
    assert by_id[leg.start_swing_id].bar_index < by_id[leg.end_swing_id].bar_index
    end_swing = latest_low if leg.direction == "down" else latest_high
    assert leg.end_swing_id == end_swing.swing_id
    start_swing = by_id[leg.start_swing_id]
    assert start_swing.kind == ("high" if leg.direction == "down" else "low")
    # The start is the nearest opposite swing before the end, never the first one.
    assert start_swing.bar_index == max(
        swing.bar_index
        for swing in structured.swings
        if swing.kind == start_swing.kind and swing.bar_index < end_swing.bar_index
    )

    relaxed = replace(app_config.location, require_confirmed_structure=False)
    result = location.evaluate(context, structured, relaxed, app_config.indicators)
    assert result.source_structure_id == leg.leg_id
    assert result.direction == leg.direction


def test_invalidated_parent_leg_disables_every_entry(make_closes, make_context, app_config):
    closes = UP_LEG + [107.0, 106.0, 104.0, 103.0]
    _, context, structured = build(make_closes, make_context, app_config, closes)
    relaxed = replace(app_config.location, require_confirmed_structure=False)

    result = location.evaluate(context, structured, relaxed, app_config.indicators)

    assert result.valid is True
    assert all(zone.active is False for zone in result.zones)
    assert result.price_in_zone is False
    assert result.entry_eligible is False
    assert "LOCATION_ZONE_INVALIDATED" in {reason.code for reason in result.reasons}
    assert structured.parent_leg is not None and structured.parent_leg.valid is False
