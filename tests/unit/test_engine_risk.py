"""Tests for Engine 08 — all 12 risk gates fail-closed (DEC-04 Option A)."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from types import SimpleNamespace

from saridpol_vista.data.models import SymbolSpec
from saridpol_vista.risk.supervisor import OrderIntent, PortfolioState, authorize


def _spec() -> SymbolSpec:
    return SymbolSpec("BTCUSD", (), 1.0, 0.01, 0.01, 0.01, 0.01, 10.0, (), "USD", digits=2)


def _cfg(**overrides):
    base = dict(
        risk_per_trade_pct=0.5,
        max_daily_loss_pct=2.0,
        max_daily_drawdown_pct=3.0,
        max_total_drawdown_pct=10.0,
        max_open_positions=1,
        max_aggregate_exposure_pct=500.0,
        max_correlated_exposure_pct=500.0,
        max_portfolio_risk_pct=1.5,
        max_spread_atr=0.15,
        duplicate_order_window_s=30,
        emergency_stop=False,
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def _intent(**overrides) -> OrderIntent:
    t = datetime(2026, 1, 1, 1, 0, tzinfo=timezone.utc)
    base = dict(
        intent_id="INT-1",
        setup_id="SET-1",
        plan_id="PLN-1",
        client_order_id="ORD-1",
        symbol="BTCUSD",
        side="buy",
        entry_price=50000.0,
        stop_price=49500.0,
        target_price=51500.0,
        net_rr=2.5,
        spread_price=2.0,
        atr=200.0,
        decision_time=t,
        config_hash="abc",
    )
    base.update(overrides)
    return OrderIntent(**base)


def _portfolio(**overrides) -> PortfolioState:
    base = dict(
        equity=10000.0,
        balance=10000.0,
        daily_realized_pnl=0.0,
        daily_unrealized_pnl=0.0,
        daily_high_equity=10000.0,
        peak_equity=10000.0,
        open_positions_count=0,
        active_reservations_count=0,
        open_exposure_pct=0.0,
        correlated_exposure_pct=0.0,
        open_portfolio_risk_pct=0.0,
        recent_order_keys={},
        session_open=True,
        emergency_stop=False,
        health_state="READY",
    )
    base.update(overrides)
    return PortfolioState(**base)


def test_approve_valid_intent() -> None:
    dec = authorize(_intent(), _portfolio(), _spec(), _cfg())
    assert dec.approved and dec.position_size == 0.1 and dec.reservation_id is not None


def test_all_12_risk_gates_reject_in_order() -> None:
    s = _spec()
    c = _cfg()
    i = _intent()
    p = _portfolio()

    assert authorize(i, replace(p, emergency_stop=True), s, c).failed_checks == ("RISK_EMERGENCY_STOP",)
    assert authorize(i, replace(p, health_state="DEGRADED"), s, c).failed_checks == ("RISK_EMERGENCY_STOP",)
    assert authorize(i, replace(p, recent_order_keys={"ORD-1": i.decision_time}), s, c).failed_checks == ("RISK_DUPLICATE_ORDER",)
    assert authorize(i, replace(p, session_open=False), s, c).failed_checks == ("MARKET_SESSION_CLOSED",)
    assert authorize(replace(i, spread_price=None), p, s, c).failed_checks == ("SPREAD_TOO_WIDE",)
    assert authorize(replace(i, spread_price=100.0), p, s, c).failed_checks == ("SPREAD_TOO_WIDE",)
    assert authorize(i, replace(p, equity=0.0), s, c).failed_checks == ("RISK_PER_TRADE_EXCEEDED",)
    assert authorize(i, replace(p, daily_realized_pnl=-250.0), s, c).failed_checks == ("DAILY_LOSS_LIMIT",)
    assert authorize(i, replace(p, daily_high_equity=10500.0), s, c).failed_checks == ("DAILY_DRAWDOWN_LIMIT",)
    assert authorize(i, replace(p, peak_equity=12000.0), s, c).failed_checks == ("MAX_DRAWDOWN_LIMIT",)
    assert authorize(i, replace(p, active_reservations_count=1), s, c).failed_checks == ("MAX_OPEN_POSITIONS",)
    assert authorize(i, p, s, _cfg(max_aggregate_exposure_pct=10.0)).failed_checks == ("AGGREGATE_EXPOSURE_LIMIT",)
    assert authorize(i, p, s, _cfg(max_correlated_exposure_pct=10.0)).failed_checks == ("CORRELATED_EXPOSURE_LIMIT",)
    assert authorize(i, replace(p, open_portfolio_risk_pct=1.4), s, c).failed_checks == ("PORTFOLIO_RISK_LIMIT",)
