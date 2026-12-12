"""Regression tests: one per fixed bug. Never delete these."""

from __future__ import annotations

from saridpol_vista.store.bar_store import BarStore
from tests.conftest import ROOT


def test_bar_store_window_slices_without_type_error(make_bar):
    """Bug: deque slicing raised TypeError in BarStore.window()."""

    store = BarStore("BTCUSD", "M5")
    for index in range(3):
        store.append(make_bar(index))

    window = store.window(2)
    assert len(window) == 2
    assert window[-1].open_time == make_bar(2).open_time
    assert store.window(10) == store.bars


def test_gitignore_keeps_the_data_package_visible():
    """Bug: an unanchored data/ rule hid src/saridpol_vista/data from Git."""

    lines = [
        line.strip()
        for line in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert "/data/" in lines
    assert "data/" not in lines

    import saridpol_vista.data.models  # noqa: F401
    from saridpol_vista.data.models import Bar  # noqa: F401
