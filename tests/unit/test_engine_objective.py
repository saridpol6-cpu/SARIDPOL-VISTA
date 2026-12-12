"""Tests for Engine 07 Objective & Trade Management (DEC-03 Option A, T08)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from saridpol_vista.core.engines.entry import EntryCandidate
from saridpol_vista.core.engines.objective import PositionState, compute_costs, manage, plan
from saridpol_vista.data.models import Bar, CommissionSpec, SymbolSpec


def _spec(digits: int | None = 2, comm_val: float = 0.0, comm_side: str = "round_turn") -> SymbolSpec:
    return SymbolSpec(
        symbol="BTCUSD",
        aliases=(),
        contract_size=1.0,
        tick_size=0.01,
        tick_value=0.01,
        volume_step=0.01,
        volume_min=0.01,
        volume_max=10.0,
        sessions=(),
        currency="USD",
        digits=digits,
        commission=CommissionSpec("per_lot", comm_val, comm_side, "USD"),
    )


def _cand(entry: float = 100.0, stop: float = 98.0, side: str = "buy") -> EntryCandidate:
    t = datetime(2026, 1, 1, 1, 0, tzinfo=timezone.utc)
    return EntryCandidate("CND-1", "SET-1", "B_confirmed", side, "first_directional", "first_directional", t, t, entry, stop, "Z-1", 0.5, 20, ())


def test_cost_precedence_no_double_counting() -> None:
    spec = _spec(digits=2, comm_val=7.0, comm_side="round_turn")
    obj = SimpleNamespace(slippage_points=5)
    bt = SimpleNamespace(spread_points=20, slippage_points=10, commission_per_lot=3.0)

    # Backtest mode uses backtest_cfg ONLY (not adding objective slippage or spec commission)
    costs_bt, err = compute_costs(spec, "backtest", None, obj, bt)
    assert err is None and costs_bt is not None
    assert costs_bt.cost_source == "backtest_config"
    assert costs_bt.spread_cost == 0.20
    assert costs_bt.slippage_cost == 0.10
    assert costs_bt.commission_cost == 3.0

    # Non-backtest mode fails closed when live spread missing
    costs_live_missing, err2 = compute_costs(spec, "paper", None, obj, bt)
    assert costs_live_missing is None and err2 is not None
    assert err2.code == "OBJECTIVE_MISSING_SPREAD"

    # Missing digits fails closed when point conversion required
    spec_no_digits = _spec(digits=None)
    costs_nd, err3 = compute_costs(spec_no_digits, "paper", 0.2, obj, None)
    assert costs_nd is None and err3 is not None
    assert err3.code == "OBJECTIVE_MISSING_DIGITS"


def test_plan_rejects_low_net_rr_and_accepts_valid() -> None:
    t = datetime(2026, 1, 1, 1, 0, tzinfo=timezone.utc)
    ctx = SimpleNamespace(symbol="BTCUSD", mode="backtest", spec=_spec(), spread=SimpleNamespace(current=0.5))
    obj_tight = SimpleNamespace(target_model="risk_multiple", risk_multiples=(1.2,), min_net_rr=1.5, slippage_points=5)
    tp_bad = plan(ctx, _cand(), None, obj_tight)
    assert not tp_bad.valid and tp_bad.reasons[0].code == "OBJECTIVE_NET_RR_TOO_LOW"

    obj_ok = SimpleNamespace(target_model="risk_multiple", risk_multiples=(2.5, 3.5), min_net_rr=1.5, slippage_points=5)
    tp_ok = plan(ctx, _cand(), None, obj_ok)
    assert tp_ok.valid and tp_ok.net_rr >= 1.5


def test_manage_stop_first_tie_break_partial_and_monotonic() -> None:
    spec = _spec()
    t0 = datetime(2026, 1, 1, 1, 0, tzinfo=timezone.utc)
    pos = PositionState(
        "P-1", "SET-1", "PLN-1", "BTCUSD", "buy",
        0.03, 0.03, 0.03, 100.0, 98.0, 98.0, 100.0, 100.0, 0.0, (), False, False, 1, "OPEN",
    )
    mgmt = SimpleNamespace(breakeven_at_r=1.0, trail_start_r=1.5, trail_distance_r=0.5, partial_close=({"at_r": 1.0, "fraction": 0.5},), time_exit_bars=288, structure_exit=True)
    # Same-bar stop & target hit -> stop-first
    b_both = Bar("BTCUSD", "M5", t0, t0 + timedelta(minutes=5), t0 + timedelta(minutes=5), 100.0, 110.0, 97.5, 105.0, 100.0)
    dec_stop = manage(b_both, pos, None, spec, mgmt)
    assert dec_stop.action == "close" and dec_stop.close_qty == 0.03

    # Partial close floored to volume_step (0.03 * 0.5 = 0.015 -> 0.01)
    b_up = Bar("BTCUSD", "M5", t0, t0 + timedelta(minutes=5), t0 + timedelta(minutes=5), 100.0, 103.0, 99.5, 102.5, 100.0)
    dec_part = manage(b_up, pos, None, spec, mgmt)
    assert dec_part.action == "take_partial" and dec_part.close_qty == 0.01 and dec_part.stage_index == 0

    # Monotonic stop: never move below active_stop
    pos_be = PositionState(
        "P-1", "SET-1", "PLN-1", "BTCUSD", "buy",
        0.02, 0.02, 0.02, 100.0, 98.0, 101.5, 103.0, 100.0, 0.0, (0,), True, True, 2, "TRAILING",
    )
    b_flat = Bar("BTCUSD", "M5", t0, t0 + timedelta(minutes=5), t0 + timedelta(minutes=5), 102.0, 102.5, 101.8, 102.0, 100.0)
    dec_hold = manage(b_flat, pos_be, None, spec, mgmt)
    assert dec_hold.action == "hold"
