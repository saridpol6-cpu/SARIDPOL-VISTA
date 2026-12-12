"""Tests for extended SymbolSpec metadata & strict validation (SYM-01..SYM-03)."""

from __future__ import annotations

import pytest

from saridpol_vista.data.models import SymbolSpec
from saridpol_vista.data.symbols import load_symbol_spec, parse_symbol_spec
from saridpol_vista.errors import ConfigError, DataIntegrityError


def test_btcusd_yaml_preserves_metadata() -> None:
    spec = load_symbol_spec("configs/symbols/BTCUSD.yaml")
    assert spec.digits == 2
    assert spec.point_size == pytest.approx(0.01)
    assert spec.spread is not None
    assert spec.spread.model == "fixed"
    assert spec.spread.typical_points == 20
    assert spec.spread.max_points == 100
    assert spec.commission is not None
    assert spec.commission.model == "per_lot"
    assert spec.commission.value == 0.0
    assert spec.swap is not None
    assert spec.swap.long_per_lot == 0.0
    assert spec.swap.short_per_lot == 0.0


def test_strict_validation_rejects_invalid_tick_value_and_volume_min() -> None:
    base = {
        "symbol": "BTCUSD",
        "contract_size": 1.0,
        "tick_size": 0.01,
        "tick_value": 0.0,
        "volume_step": 0.01,
        "volume_min": 0.01,
        "volume_max": 10.0,
    }
    with pytest.raises(ConfigError, match="tick_value"):
        parse_symbol_spec(base)

    bad_vol = dict(base, tick_value=0.01, volume_min=0.0)
    with pytest.raises(ConfigError, match="volume_min"):
        parse_symbol_spec(bad_vol)

    bad_digits = dict(base, tick_value=0.01, digits=-1)
    with pytest.raises(ConfigError, match="digits"):
        parse_symbol_spec(bad_digits)


def test_backward_compatible_symbol_spec_construction() -> None:
    spec = SymbolSpec(
        symbol="BTCUSD",
        aliases=(),
        contract_size=1.0,
        tick_size=0.01,
        tick_value=0.01,
        volume_step=0.01,
        volume_min=0.01,
        volume_max=100.0,
        sessions=(),
        currency="USD",
    )
    assert spec.digits is None
    assert spec.point_size is None
    with pytest.raises(DataIntegrityError, match="tick_value"):
        SymbolSpec(
            symbol="X",
            aliases=(),
            contract_size=1.0,
            tick_size=0.01,
            tick_value=0.0,
            volume_step=0.01,
            volume_min=0.01,
            volume_max=10.0,
            sessions=(),
            currency="USD",
        )
