"""Runnable R08 vertical-slice demo using deterministic synthetic BTCUSD bars.

Never connects to MT5 or sends any real/demo order. Uses FakeBroker + in-memory
SQLite to demonstrate:
  closed synthetic bars -> E01..E05 -> E06 -> E07 -> E08 -> SQLite -> FakeBroker
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from saridpol_vista.config import load_config
from saridpol_vista.core.models import MarketContext, SpreadSnapshot, TimeframeView
from saridpol_vista.data.models import Bar
from saridpol_vista.data.symbols import load_symbol_spec
from saridpol_vista.execution.fake_broker import FakeBroker
from saridpol_vista.persistence.sqlite_store import SQLiteOrderStore
from saridpol_vista.risk.supervisor import PortfolioState
from saridpol_vista.strategy.pipeline import run_vertical_slice


def build_synthetic_uptrend(symbol: str = "BTCUSD", count: int = 80) -> tuple[Bar, ...]:
    start = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc)
    bars: list[Bar] = []
    price = 50000.0
    for i in range(count):
        # Clean stair-step impulse with mild pullback so E01-E05 stay realistic
        if 45 <= i <= 50:
            delta = -25.0
        else:
            delta = 40.0 if (i % 6 != 0) else -15.0
        o = price
        c = o + delta
        h = max(o, c) + 20.0
        l = min(o, c) - 15.0
        t0 = start + timedelta(minutes=5 * i)
        t1 = t0 + timedelta(minutes=5)
        bars.append(Bar(symbol, "M5", t0, t1, t1, o, h, l, c, 120.0))
        price = c
    return tuple(bars)


def main() -> int:
    cfg = load_config("configs/default.yaml")
    spec = load_symbol_spec(cfg.symbol.spec_file)
    bars = build_synthetic_uptrend(spec.symbol)
    decision_time = bars[-1].close_time
    ctx = MarketContext(
        symbol=spec.symbol,
        decision_time=decision_time,
        mode="backtest",
        spec=spec,
        timeframes={
            "entry": TimeframeView("M5", bars),
            "setup": TimeframeView("M5", bars),
            "context": TimeframeView("M5", bars),
        },
        timezone=timezone.utc,
        spread=SpreadSnapshot(current=2.0, history=(2.0,) * 25, unit="price", source="synthetic"),
    )
    portfolio = PortfolioState(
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
    store = SQLiteOrderStore(":memory:")
    broker = FakeBroker(mode="fill")
    try:
        outcome = run_vertical_slice(ctx, cfg, portfolio, store, broker)
    finally:
        store.close()

    print(f"SARIDPOL VISTA R08 Vertical Slice Demo ({ctx.symbol}, {decision_time.isoformat()})")
    print(f"  Regime:    {outcome.regime_result.regime} (valid={outcome.regime_result.valid}, spread={outcome.regime_result.spread_state})")
    print(f"  Value:     {outcome.value_result.state} (VAS={outcome.value_result.vas:+.3f})")
    print(f"  Structure: {outcome.structure_result.state} (dir={outcome.structure_result.direction})")
    print(f"  Location:  entry_eligible={outcome.location_result.entry_eligible}, zones={len(outcome.location_result.zones)}")
    print(f"  Candle:    dir={outcome.candle_result.direction}, mom={outcome.candle_result.momentum}")
    print(f"  Entry E06: {outcome.entry_result.status} (reasons={outcome.reasons})")
    print(f"  Outcome:   {outcome.status}")
    if outcome.risk_decision is not None:
        print(f"  Risk E08:  approved={outcome.risk_decision.approved}, size={outcome.risk_decision.position_size}")
    if outcome.execution_response is not None:
        print(f"  FakeBroker: {outcome.execution_response.status} ticket={outcome.execution_response.broker_ticket}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
