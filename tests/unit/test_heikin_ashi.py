"""T02 Heikin-Ashi accuracy. Expected values are hand-computed from the formula."""

from __future__ import annotations

import pytest

from saridpol_vista.core.indicators.heikin_ashi import (
    HeikinAshi,
    ha_momentum,
    ha_persistence,
    ha_series,
)

# Hand-computed from docs/formula-specification.md section 1 (synthetic seed).
EXPECTED = [
    # open, high, low, close
    (102.5, 110.0, 90.0, 101.25),
    (101.875, 115.0, 100.0, 108.0),
    (104.9375, 120.0, 104.9375, 112.25),
    (108.59375, 112.0, 100.0, 105.75),
    (107.171875, 107.171875, 98.0, 102.5),
]

RAW = [
    # open, high, low, close
    (100.0, 110.0, 90.0, 105.0),
    (105.0, 115.0, 100.0, 112.0),
    (112.0, 120.0, 108.0, 109.0),
    (109.0, 112.0, 100.0, 102.0),
    (102.0, 106.0, 98.0, 104.0),
]


def build(make_bar):
    return [
        make_bar(index, o=open_, h=high, l=low, c=close)
        for index, (open_, high, low, close) in enumerate(RAW)
    ]


def test_hand_computed_values(make_bar):
    calc = HeikinAshi(seed="synthetic")
    for index, bar in enumerate(build(make_bar)):
        ha = calc.update(bar)
        expected_open, expected_high, expected_low, expected_close = EXPECTED[index]
        assert ha.open == pytest.approx(expected_open)
        assert ha.high == pytest.approx(expected_high)
        assert ha.low == pytest.approx(expected_low)
        assert ha.close == pytest.approx(expected_close)


def test_both_seeds_first_bar(make_bar):
    bars = build(make_bar)

    synthetic = HeikinAshi(seed="synthetic").update(bars[0])
    assert (synthetic.open, synthetic.close) == (pytest.approx(102.5), pytest.approx(101.25))

    raw_close = HeikinAshi(seed="raw_close").update(bars[0])
    assert (raw_close.open, raw_close.close) == (pytest.approx(100.0), pytest.approx(105.0))
    assert raw_close.high == pytest.approx(110.0)
    assert raw_close.low == pytest.approx(90.0)

    with pytest.raises(ValueError, match="ha_seed"):
        HeikinAshi(seed="invented")


def test_invariants_for_every_bar(make_bar):
    for ha in ha_series(build(make_bar)):
        assert ha.high >= max(ha.open, ha.close)
        assert ha.low <= min(ha.open, ha.close)
        assert 0.0 <= ha.body_ratio <= 1.0
        assert 0.0 <= ha.upper_wick_ratio <= 1.0
        assert 0.0 <= ha.lower_wick_ratio <= 1.0
        total = ha.body_ratio + ha.upper_wick_ratio + ha.lower_wick_ratio
        assert total == pytest.approx(1.0)


def test_history_does_not_change_when_a_bar_is_appended(make_bar):
    calc = HeikinAshi(seed="synthetic")
    bars = build(make_bar)
    for bar in bars[:3]:
        calc.update(bar)
    frozen = tuple(calc.bars)

    calc.update(bars[3])

    assert tuple(calc.bars[:3]) == frozen


def test_derived_features(make_bar):
    ha_bars = ha_series(build(make_bar))

    assert [ha.direction for ha in ha_bars] == [-1, 1, 1, -1, -1]
    assert [ha.consecutive_count for ha in ha_bars] == [1, 1, 2, 1, 2]

    atr_values = [1.0] * len(ha_bars)
    momentum = ha_momentum(ha_bars, atr_values, window=2)
    assert momentum[0] is None and momentum[1] is None
    assert momentum[2] == pytest.approx(1.0)  # clamped from (112.25 - 101.25) / 2
    assert momentum[4] == pytest.approx(-1.0)  # clamped from (102.5 - 112.25) / 2

    persistence = ha_persistence(ha_bars, window=5)
    assert persistence[3] is None
    assert persistence[4] == pytest.approx(3 / 5)

    with pytest.raises(ValueError, match="momentum window"):
        ha_momentum(ha_bars, atr_values, window=0)
    with pytest.raises(ValueError, match="aligned"):
        ha_momentum(ha_bars, atr_values[:2], window=1)
    with pytest.raises(ValueError, match="persistence window"):
        ha_persistence(ha_bars, window=0)

    no_atr = ha_momentum(ha_bars, [None] * len(ha_bars), window=1)
    assert all(value is None for value in no_atr)
