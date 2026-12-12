"""End-to-end integration tests for R08 vertical slice, SQLite & FakeBroker."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from saridpol_vista.config import load_config
from saridpol_vista.core.models import MarketContext, SpreadSnapshot, TimeframeView
from saridpol_vista.data.models import Bar
from saridpol_vista.data.symbols import load_symbol_spec
from saridpol_vista.execution.fake_broker import FakeBroker
from saridpol_vista.persistence.sqlite_store import SQLiteOrderStore
from saridpol_vista.risk.supervisor import PortfolioState
from saridpol_vista.strategy.pipeline import reconcile_unresolved, run_vertical_slice


def _bars(symbol: str = "BTCUSD", count: int = 80) -> tuple[Bar, ...]:
    start = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc)
    bars: list[Bar] = []
    price = 50000.0
    for i in range(count):
        delta = -25.0 if 45 <= i <= 50 else (40.0 if i % 6 != 0 else -15.0)
        o = price
        c = o + delta
        t0 = start + timedelta(minutes=5 * i)
        t1 = t0 + timedelta(minutes=5)
        bars.append(Bar(symbol, "M5", t0, t1, t1, o, max(o, c) + 20.0, min(o, c) - 15.0, c, 120.0))
        price = c
    return tuple(bars)


def _portfolio() -> PortfolioState:
    return PortfolioState(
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


def test_vertical_slice_runs_deterministically() -> None:
    cfg = load_config("configs/default.yaml")
    spec = load_symbol_spec(cfg.symbol.spec_file)
    bars = _bars(spec.symbol)
    ctx = MarketContext(
        symbol=spec.symbol,
        decision_time=bars[-1].close_time,
        mode="backtest",
        spec=spec,
        timeframes={"entry": TimeframeView("M5", bars), "setup": TimeframeView("M5", bars), "context": TimeframeView("M5", bars)},
        timezone=timezone.utc,
        spread=SpreadSnapshot(current=2.0, history=(2.0,) * 25, unit="price", source="synthetic"),
    )
    store1, store2 = SQLiteOrderStore(":memory:"), SQLiteOrderStore(":memory:")
    try:
        o1 = run_vertical_slice(ctx, cfg, _portfolio(), store1, FakeBroker())
        o2 = run_vertical_slice(ctx, cfg, _portfolio(), store2, FakeBroker())
        assert o1.status == o2.status
        assert o1.entry_result.input_snapshot_id == o2.entry_result.input_snapshot_id
        assert o1.reasons == o2.reasons
    finally:
        store1.close()
        store2.close()


def test_sqlite_idempotency_and_timeout_reconciliation() -> None:
    now = datetime(2026, 1, 1, 5, 0, tzinfo=timezone.utc)
    store = SQLiteOrderStore(":memory:")
    broker = FakeBroker(mode="timeout_after_fill")
    try:
        first = store.persist_approved_intent(
            intent_id="INT-1",
            setup_id="SET-1",
            reservation_id="RES-1",
            client_order_id="ORD-DUP-1",
            symbol="BTCUSD",
            side="buy",
            quantity=0.05,
            risk_amount=25.0,
            entry_ref_price=50000.0,
            stop_price=49500.0,
            target_price=51000.0,
            config_hash="cfg123",
            event_time=now,
        )
        second = store.persist_approved_intent(
            intent_id="INT-2",
            setup_id="SET-1",
            reservation_id="RES-2",
            client_order_id="ORD-DUP-1",
            symbol="BTCUSD",
            side="buy",
            quantity=0.05,
            risk_amount=25.0,
            entry_ref_price=50000.0,
            stop_price=49500.0,
            target_price=51000.0,
            config_hash="cfg123",
            event_time=now,
        )
        assert first is True and second is False

        # Simulate timeout after broker recorded fill
        from saridpol_vista.errors import BrokerTimeout
        from saridpol_vista.execution.ports import OrderRequest
        try:
            broker.submit(OrderRequest("ORD-DUP-1", "SET-1", "BTCUSD", "buy", 0.05, 50000.0, 49500.0, 51000.0, now))
        except BrokerTimeout:
            store.update_order_outcome(
                client_order_id="ORD-DUP-1",
                status="UNKNOWN_TIMEOUT",
                broker_ticket=None,
                filled_qty=0.0,
                reservation_status="RESERVED",
                reason="timeout",
                event_time=now,
            )

        assert len(store.list_unresolved_orders()) == 1
        fixed = reconcile_unresolved(store, broker, now)
        assert fixed == 1
        assert store.get_order("ORD-DUP-1")["status"] == "FILLED"
        assert store.get_reservation("RES-1")["status"] == "COMMITTED"
        assert broker.submit_calls == 1
        assert len(store.audit_entries()) >= 3
    finally:
        store.close()
