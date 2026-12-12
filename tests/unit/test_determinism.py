"""Determinism and look-ahead checks for every engine (INV-07, INV-02)."""

from __future__ import annotations

from dataclasses import replace

from saridpol_vista.core.engines import candle, location, regime, structure, value


def uptrend(count: int = 80) -> list[float]:
    return [100.0 + 0.4 * index for index in range(count)]


def _run_all(context, app_config):
    structured = structure.evaluate(context, app_config.structure, app_config.indicators)
    return {
        "candle": candle.evaluate(context, app_config.candle, app_config.indicators),
        "value": value.evaluate(context, app_config.value, app_config.indicators),
        "structure": structured,
        "regime": regime.evaluate(context, app_config.regime, app_config.indicators),
        "location": location.evaluate(
            context,
            replace(structured, state="STRUCTURE_CONFIRMED"),
            app_config.location,
            app_config.indicators,
        ),
    }


def test_every_engine_is_deterministic(make_closes, make_context, app_config):
    context = make_context(make_closes(uptrend()))
    first = _run_all(context, app_config)
    second = _run_all(context, app_config)

    for name in first:
        assert first[name] == second[name], name
        assert first[name].input_snapshot_id == second[name].input_snapshot_id, name


def test_results_do_not_change_when_a_future_bar_is_appended(
    make_closes, make_context, app_config
):
    bars = make_closes(uptrend())
    cutoff = bars[-1].close_time
    before = _run_all(make_context(bars), app_config)

    future = make_closes(uptrend() + [bars[-1].close + 20.0], spread=0.5)
    after = _run_all(make_context(future, decision_time=cutoff), app_config)

    for name in before:
        assert before[name] == after[name], name


def test_snapshot_id_changes_with_new_input(make_closes, make_context, app_config):
    bars = make_closes(uptrend())
    early = candle.evaluate(
        make_context(bars, decision_time=bars[-2].close_time), app_config.candle, app_config.indicators
    )
    late = candle.evaluate(make_context(bars), app_config.candle, app_config.indicators)

    assert early.input_snapshot_id != late.input_snapshot_id
