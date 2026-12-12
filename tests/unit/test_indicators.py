"""Indicator Core basics: EMA and ATR against hand-computed values."""

from __future__ import annotations

import pytest

from saridpol_vista.core.indicators.atr import ATR
from saridpol_vista.core.indicators.ema import EMA
from saridpol_vista.core.types import clamp


def test_ema_matches_hand_computation():
    ema = EMA(3)  # alpha = 0.5
    values = [ema.update(price) for price in (1.0, 2.0, 3.0)]
    assert values == [pytest.approx(1.0), pytest.approx(1.5), pytest.approx(2.25)]
    assert ema.value == pytest.approx(2.25)

    ema.reset()
    assert ema.value is None
    assert ema.update(5.0) == pytest.approx(5.0)

    with pytest.raises(ValueError, match="positive integer"):
        EMA(0)
    with pytest.raises(ValueError, match="finite"):
        ema.update(float("nan"))


def test_atr_uses_wilder_smoothing(make_bar):
    atr = ATR(period=2)
    first = make_bar(0, o=100.0, h=102.0, l=100.0, c=101.0)
    second = make_bar(1, o=101.0, h=104.0, l=101.0, c=103.0)
    third = make_bar(2, o=103.0, h=105.0, l=102.0, c=104.0)

    assert atr.update(first) is None
    assert atr.update(second) == pytest.approx(2.5)  # mean of TR 2 and 3
    assert atr.update(third) == pytest.approx(2.75)  # (2.5 * 1 + 3) / 2

    atr.reset()
    assert atr.value is None
    assert atr.update(first) is None

    with pytest.raises(ValueError, match="positive integer"):
        ATR(0)


def test_atr_true_range_uses_previous_close(make_bar):
    atr = ATR(period=2)
    atr.update(make_bar(0, o=100.0, h=100.0, l=100.0, c=100.0))
    # Gap up: TR = max(high-low, |high-prev_close|, |low-prev_close|) = 10
    value = atr.update(make_bar(1, o=110.0, h=110.0, l=108.0, c=108.0))
    assert value == pytest.approx((0.0 + 10.0) / 2)


def test_clamp():
    assert clamp(2.0, -1.0, 1.0) == 1.0
    assert clamp(-2.0, -1.0, 1.0) == -1.0
    assert clamp(0.25, -1.0, 1.0) == 0.25
