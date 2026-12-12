"""T01 market data integrity, plus bar store rules."""

from __future__ import annotations

import pytest

from saridpol_vista.data.validation import check_sequence
from saridpol_vista.errors import DataIntegrityError
from saridpol_vista.store.bar_store import BarStore


def test_duplicate_timestamp_is_rejected(make_bar):
    bars = [make_bar(0), make_bar(1), make_bar(1)]
    with pytest.raises(DataIntegrityError, match="duplicate bar"):
        check_sequence(bars)


def test_missing_bar_is_detected(make_bar):
    bars = [make_bar(0), make_bar(2)]
    with pytest.raises(DataIntegrityError, match="missing bar"):
        check_sequence(bars)
    assert len(check_sequence(bars, reject_gaps=False)) == 2


def test_bad_ohlc_is_rejected(make_bar):
    with pytest.raises(DataIntegrityError, match="below low"):
        make_bar(0, h=90.0, l=100.0)
    with pytest.raises(DataIntegrityError, match="close"):
        make_bar(0, o=100.0, h=110.0, l=90.0, c=120.0)


def test_bars_are_ordered_by_time_after_load(make_bar):
    bars = [make_bar(2), make_bar(0), make_bar(1)]
    ordered = check_sequence(bars)
    assert [bar.open_time for bar in ordered] == sorted(bar.open_time for bar in bars)
    assert len(ordered) == 3


def test_available_time_before_close_time_is_rejected(make_bar):
    with pytest.raises(DataIntegrityError, match="available_time"):
        make_bar(0, available_time=make_bar(0).open_time)


# -- bar store -------------------------------------------------------------


def test_store_rejects_forming_bar(make_bar):
    store = BarStore("BTCUSD", "M5")
    bar = make_bar(0)
    with pytest.raises(DataIntegrityError, match="forming bar"):
        store.append(bar, now=bar.open_time)
    assert len(store) == 0


def test_store_duplicate_policy(make_bar):
    bar = make_bar(0)
    with pytest.raises(DataIntegrityError, match="duplicate bar"):
        store = BarStore("BTCUSD", "M5")
        store.append(bar)
        store.append(bar)

    dropping = BarStore("BTCUSD", "M5", duplicate_policy="drop")
    assert dropping.append(bar) is True
    assert dropping.append(bar) is False
    assert len(dropping) == 1


def test_store_gap_and_order_rules(make_bar):
    strict = BarStore("BTCUSD", "M5")
    strict.append(make_bar(0))
    with pytest.raises(DataIntegrityError, match="missing bar"):
        strict.append(make_bar(2))

    relaxed = BarStore("BTCUSD", "M5", reject_gaps=False)
    relaxed.append(make_bar(0))
    relaxed.append(make_bar(2))
    assert len(relaxed) == 2

    with pytest.raises(DataIntegrityError, match="older than the last bar"):
        relaxed.append(make_bar(1))


def test_store_rejects_other_symbol_and_trims(make_bar):
    store = BarStore("BTCUSD", "M5", max_bars=2)
    with pytest.raises(DataIntegrityError, match="does not belong"):
        store.append(make_bar(0, symbol="ETHUSD"))

    for index in range(3):
        store.append(make_bar(index))

    assert len(store) == 2
    assert store.window(1)[0].open_time == make_bar(2).open_time
    assert store.last.open_time == make_bar(2).open_time
    assert store.window(0) == ()
