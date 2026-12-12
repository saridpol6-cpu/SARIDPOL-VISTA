"""T05 Structure detection: swings, labels, breaks, invalidation, look-ahead."""

from __future__ import annotations

from dataclasses import replace

import pytest

from saridpol_vista.core.engines import structure


def zigzag_closes() -> list[float]:
    closes: list[float] = []
    price = 100.0
    for leg in (3, -2, 3, -2, 3, -2, 3):
        step = 0.5 if leg > 0 else -0.5
        for _ in range(abs(leg) * 3):
            price += step
            closes.append(price)
    return closes


def test_swing_is_confirmed_only_at_i_plus_strength(make_closes, make_context, app_config):
    bars = make_closes([100, 101, 102, 103, 104, 105, 104, 103, 102])
    result = structure.evaluate(make_context(bars), app_config.structure, app_config.indicators)

    swings = {swing.bar_index: swing for swing in result.swings}
    assert 5 in swings
    swing = swings[5]
    assert swing.kind == "high"
    assert swing.price == pytest.approx(105.5)
    assert swing.confirmation_time == bars[7].close_time
    assert swing.event_time == bars[5].close_time
    assert swing.confirmation_time > swing.event_time


def test_no_swing_before_its_confirmation_bar(make_closes, make_context, app_config):
    bars = make_closes([100, 101, 102, 103, 104, 105, 104])
    result = structure.evaluate(make_context(bars), app_config.structure, app_config.indicators)

    assert result.swings == ()
    assert all(event.confirmation_time <= result.decision_time for event in result.events)


def test_rising_fixture_gives_hh_hl_and_confirmed_structure(
    make_closes, make_context, app_config
):
    result = structure.evaluate(
        make_context(make_closes(zigzag_closes())), app_config.structure, app_config.indicators
    )

    labels = [swing.label for swing in result.swings]
    assert "HH" in labels and "HL" in labels
    assert result.direction == "up"
    assert result.state == "STRUCTURE_CONFIRMED"
    assert result.parent_structure_id is not None
    assert result.parent_structure_id.startswith("LEG-")
    assert result.invalidation_rule.startswith("a close below")


def test_wick_break_is_not_a_confirmed_break(make_closes, make_bar, make_context, app_config):
    bars = make_closes([100, 101, 102, 103, 104, 105, 104, 103, 102])
    bars.append(make_bar(9, o=104.5, h=106.0, l=100.0, c=104.5))

    result = structure.evaluate(make_context(bars), app_config.structure, app_config.indicators)
    kinds = [event.kind for event in result.events]

    assert "WICK_BREAK" in kinds
    assert "BOS" not in kinds and "CHOCH" not in kinds
    assert all(event.close_confirmed is False for event in result.events)
    assert result.state != "CLOSE_CONFIRMED"


def test_rejection_shape_is_a_sweep(make_closes, make_bar, make_context, app_config):
    bars = make_closes([100, 101, 102, 103, 104, 105, 104, 103, 102])
    bars.append(make_bar(9, o=104.0, h=107.0, l=103.5, c=103.6))

    result = structure.evaluate(make_context(bars), app_config.structure, app_config.indicators)
    sweeps = [event for event in result.events if event.kind == "SWEEP"]

    assert sweeps, [event.kind for event in result.events]
    assert sweeps[0].close_confirmed is False
    assert sweeps[0].level == pytest.approx(105.5)


def test_two_closed_bars_confirm_the_break(make_closes, make_context, app_config):
    closes = [100, 101, 102, 103, 104, 105, 104, 103, 102, 103, 104, 106.0, 106.5]
    bars = make_closes(closes)
    result = structure.evaluate(make_context(bars), app_config.structure, app_config.indicators)

    confirmed = [
        event for event in result.events if event.kind in ("BOS", "CHOCH") and event.close_confirmed
    ]
    assert confirmed
    assert confirmed[0].confirmation_time == bars[-1].close_time
    assert result.state in ("CLOSE_CONFIRMED", "STRUCTURE_CONFIRMED")
    assert "STRUCTURE_BOS" in {reason.code for reason in result.reasons}


def test_break_that_fails_is_marked_failed(make_closes, make_context, app_config):
    closes = [100, 101, 102, 103, 104, 105, 104, 103, 102, 103, 104, 106.0, 104.5]
    result = structure.evaluate(
        make_context(make_closes(closes)), app_config.structure, app_config.indicators
    )

    failed = [event for event in result.events if event.kind == "FAILED_BREAK"]
    assert failed
    assert failed[0].close_confirmed is False
    assert result.state == "UNCONFIRMED"


def test_invalidation_fires_and_sets_state(make_closes, make_context, app_config):
    closes = zigzag_closes() + [105.0, 104.0, 103.0, 102.0, 101.0, 100.0]
    result = structure.evaluate(
        make_context(make_closes(closes)), app_config.structure, app_config.indicators
    )

    assert result.state == "INVALIDATED"
    events = [event for event in result.events if event.kind == "INVALIDATION"]
    assert events
    assert events[0].close_confirmed is True
    assert "invalidates the bullish structure" in result.invalidation_rule


def test_single_bar_confirmation_setting(make_closes, make_context, app_config):
    cfg = replace(app_config.structure, confirm_bars=1)
    closes = [100, 101, 102, 103, 104, 105, 104, 103, 102, 103, 104, 106.0]
    result = structure.evaluate(
        make_context(make_closes(closes)), cfg, app_config.indicators
    )

    confirmed = [event for event in result.events if event.close_confirmed]
    assert confirmed and confirmed[0].kind in ("BOS", "CHOCH")


def test_historical_hh_hl_cannot_confirm_the_current_sequence(
    make_closes, make_context, app_config
):
    # Zigzag up (HH/HL), then a lower high forms: the old HH/HL pair is still in
    # the label list, but the current sequence is mixed (audit F-03).
    closes = zigzag_closes() + [106.5, 105.8, 105.2, 105.6, 106.0, 105.4, 104.6, 104.2, 104.0]
    result = structure.evaluate(
        make_context(make_closes(closes)), app_config.structure, app_config.indicators
    )

    labels = {swing.label for swing in result.swings}
    assert {"HH", "HL"} <= labels
    assert result.state == "CLOSE_CONFIRMED"
    assert result.direction == "none"
    assert result.parent_leg is None
    assert result.parent_structure_id is None
    codes = {reason.code for reason in result.reasons}
    assert "STRUCTURE_SEQUENCE_INCOMPLETE" in codes
    incomplete = [r for r in result.reasons if r.code == "STRUCTURE_SEQUENCE_INCOMPLETE"]
    assert incomplete[0].severity == "warn"


def test_breaks_carry_the_parent_structure_and_the_broken_swing(
    make_closes, make_context, app_config
):
    result = structure.evaluate(
        make_context(make_closes(zigzag_closes())), app_config.structure, app_config.indicators
    )
    by_id = {swing.swing_id: swing for swing in result.swings}
    confirmed = [
        event for event in result.events if event.kind in ("BOS", "CHOCH") and event.close_confirmed
    ]

    assert confirmed
    for event in confirmed:
        assert event.parent_structure_id is not None
        assert event.parent_structure_id.startswith("LEG-")
        assert event.swing_id in by_id
        assert event.level == pytest.approx(by_id[event.swing_id].price)


def test_a_new_swing_replaces_the_parent_leg(make_closes, make_context, app_config):
    closes = zigzag_closes()
    early = structure.evaluate(
        make_context(make_closes(closes)), app_config.structure, app_config.indicators
    )
    extended = structure.evaluate(
        make_context(make_closes(closes + [109.5, 110.0, 110.5, 110.2, 109.8, 109.4])),
        app_config.structure,
        app_config.indicators,
    )

    assert early.parent_leg is not None and extended.parent_leg is not None
    assert extended.parent_leg.end_price > early.parent_leg.end_price
    assert extended.parent_leg.end_swing_id != early.parent_leg.end_swing_id
    assert extended.parent_structure_id == extended.parent_leg.leg_id
    assert early.parent_structure_id == early.parent_leg.leg_id


def test_past_structure_does_not_repaint(make_closes, make_context, app_config):
    bars = make_closes(zigzag_closes())
    early_context = make_context(bars[:30])
    early = structure.evaluate(early_context, app_config.structure, app_config.indicators)
    full = structure.evaluate(make_context(bars), app_config.structure, app_config.indicators)

    early_events = [
        (event.event_id, event.kind, event.level, event.confirmation_time)
        for event in early.events
    ]
    replay = [
        (event.event_id, event.kind, event.level, event.confirmation_time)
        for event in full.events
        if event.confirmation_time <= early_context.decision_time
    ]

    assert early_events == replay
    assert all(
        swing.confirmation_time <= early_context.decision_time for swing in early.swings
    )
    assert all(event.confirmation_time <= early_context.decision_time for event in early.events)


def test_swing_noise_filter_keeps_significant_swings(make_closes, make_context, app_config):
    default = structure.evaluate(
        make_context(make_closes(zigzag_closes())),
        app_config.structure,
        app_config.indicators,
    )
    strict = replace(app_config.structure, min_swing_atr=50.0)
    filtered = structure.evaluate(
        make_context(make_closes(zigzag_closes())), strict, app_config.indicators
    )

    assert len(filtered.swings) < len(default.swings)
    assert len(filtered.swings) <= 1
