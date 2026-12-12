"""Minimal end-to-end R08 executable vertical slice.

Path:
  closed bars -> Engines 01-05 -> Engine 06 -> Engine 07 -> Engine 08
              -> persisted OrderIntent (SQLite) -> test-only ExecutionPort
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any

from ..config import config_hash
from ..core.engines import candle, entry, location, objective, regime, structure, value
from ..core.models import MarketContext
from ..errors import BrokerTimeout
from ..execution.ports import ExecutionPort, OrderRequest, OrderResponse
from ..persistence.sqlite_store import SQLiteOrderStore
from ..risk.supervisor import OrderIntent, PortfolioState, RiskDecision, authorize


@dataclass(frozen=True)
class VerticalSliceOutcome:
    status: str  # EXECUTED | REJECTED_BY_RISK | NO_TRADE | WAIT | DUPLICATE_SKIPPED | UNKNOWN_TIMEOUT | REJECTED_BY_BROKER
    regime_result: Any
    value_result: Any
    structure_result: Any
    location_result: Any
    candle_result: Any
    entry_result: Any
    trade_plan: Any | None
    risk_decision: RiskDecision | None
    order_intent: OrderIntent | None
    execution_response: OrderResponse | None
    reasons: tuple[str, ...]


def run_vertical_slice(
    ctx: MarketContext,
    cfg,
    portfolio: PortfolioState,
    store: SQLiteOrderStore,
    execution_port: ExecutionPort,
    *,
    mode: str | None = None,
) -> VerticalSliceOutcome:
    """Run one deterministic decision pass through E01..E08, SQLite and ExecutionPort."""
    entry_mode = mode or cfg.entry.active_mode
    cfg_digest = config_hash(cfg)

    r_res = regime.evaluate(ctx, cfg.regime, cfg.indicators)
    v_res = value.evaluate(ctx, cfg.value, cfg.indicators)
    s_res = structure.evaluate(ctx, cfg.structure, cfg.indicators)
    l_res = location.evaluate(ctx, s_res, cfg.location, cfg.indicators)
    c_res = candle.evaluate(ctx, cfg.candle, cfg.indicators)

    e_res = entry.evaluate(
        ctx,
        mode=entry_mode,
        regime=r_res,
        value=v_res,
        structure=s_res,
        location=l_res,
        candle=c_res,
        cfg=cfg.entry,
        indicators=cfg.indicators,
        structure_cfg=cfg.structure,
        risk_cfg=cfg.risk,
        candle_cfg=cfg.candle,
    )
    if e_res.status != "TRIGGERED" or e_res.candidate is None:
        return VerticalSliceOutcome(
            status="WAIT" if e_res.status == "WAIT" else "NO_TRADE",
            regime_result=r_res,
            value_result=v_res,
            structure_result=s_res,
            location_result=l_res,
            candle_result=c_res,
            entry_result=e_res,
            trade_plan=None,
            risk_decision=None,
            order_intent=None,
            execution_response=None,
            reasons=tuple(r.code for r in e_res.reasons),
        )

    cand = e_res.candidate
    t_plan = objective.plan(
        ctx,
        cand,
        l_res,
        cfg.objective,
        cfg.management,
        getattr(cfg, "backtest", None),
        atr=s_res.atr,
        max_risk_atr=cfg.entry.max_risk_atr,
    )
    if not t_plan.valid:
        return VerticalSliceOutcome(
            status="NO_TRADE",
            regime_result=r_res,
            value_result=v_res,
            structure_result=s_res,
            location_result=l_res,
            candle_result=c_res,
            entry_result=e_res,
            trade_plan=t_plan,
            risk_decision=None,
            order_intent=None,
            execution_response=None,
            reasons=tuple(r.code for r in t_plan.reasons),
        )

    spread_current = getattr(getattr(ctx, "spread", None), "current", None)
    if spread_current is None and ctx.mode == "backtest" and getattr(cfg, "backtest", None) is not None:
        point_size = getattr(ctx.spec, "point_size", None)
        if point_size is not None:
            spread_current = float(cfg.backtest.spread_points) * float(point_size)

    client_oid = "ORD-" + hashlib.sha256(
        f"{cand.setup_id}|{cand.candidate_id}|{ctx.decision_time.isoformat()}".encode("utf-8")
    ).hexdigest()[:16]
    intent_id = "INT-" + client_oid[4:]
    intent = OrderIntent(
        intent_id=intent_id,
        setup_id=cand.setup_id,
        plan_id=t_plan.plan_id,
        client_order_id=client_oid,
        symbol=ctx.symbol,
        side=cand.side,
        entry_price=t_plan.entry_reference_price,
        stop_price=t_plan.initial_stop,
        target_price=t_plan.targets[0].price if t_plan.targets else None,
        net_rr=t_plan.net_rr,
        spread_price=spread_current,
        atr=float(s_res.atr or 0.0),
        decision_time=ctx.decision_time,
        config_hash=cfg_digest,
    )

    r_dec = authorize(intent, portfolio, ctx.spec, cfg.risk, min_net_rr=cfg.objective.min_net_rr)
    if not r_dec.approved or r_dec.position_size is None or r_dec.reservation_id is None:
        return VerticalSliceOutcome(
            status="REJECTED_BY_RISK",
            regime_result=r_res,
            value_result=v_res,
            structure_result=s_res,
            location_result=l_res,
            candle_result=c_res,
            entry_result=e_res,
            trade_plan=t_plan,
            risk_decision=r_dec,
            order_intent=intent,
            execution_response=None,
            reasons=r_dec.failed_checks,
        )

    # Persist BEFORE calling execution port (idempotency & crash recovery)
    inserted = store.persist_approved_intent(
        intent_id=intent.intent_id,
        setup_id=intent.setup_id,
        reservation_id=r_dec.reservation_id,
        client_order_id=intent.client_order_id,
        symbol=intent.symbol,
        side=intent.side,
        quantity=r_dec.position_size,
        risk_amount=float(r_dec.risk_amount or 0.0),
        entry_ref_price=intent.entry_price,
        stop_price=intent.stop_price,
        target_price=intent.target_price,
        config_hash=intent.config_hash,
        event_time=ctx.decision_time,
    )
    if not inserted:
        return VerticalSliceOutcome(
            status="DUPLICATE_SKIPPED",
            regime_result=r_res,
            value_result=v_res,
            structure_result=s_res,
            location_result=l_res,
            candle_result=c_res,
            entry_result=e_res,
            trade_plan=t_plan,
            risk_decision=r_dec,
            order_intent=intent,
            execution_response=None,
            reasons=("ORDER_DUPLICATE_SKIPPED",),
        )

    req = OrderRequest(
        client_order_id=intent.client_order_id,
        setup_id=intent.setup_id,
        symbol=intent.symbol,
        side=intent.side,
        quantity=r_dec.position_size,
        entry_price=intent.entry_price,
        stop_price=intent.stop_price,
        target_price=intent.target_price,
        submitted_at=ctx.decision_time,
    )
    try:
        resp = execution_port.submit(req)
    except BrokerTimeout:
        store.update_order_outcome(
            client_order_id=intent.client_order_id,
            status="UNKNOWN_TIMEOUT",
            broker_ticket=None,
            filled_qty=0.0,
            reservation_status="RESERVED",
            reason="timeout_pending_reconcile",
            event_time=ctx.decision_time,
        )
        return VerticalSliceOutcome(
            status="UNKNOWN_TIMEOUT",
            regime_result=r_res,
            value_result=v_res,
            structure_result=s_res,
            location_result=l_res,
            candle_result=c_res,
            entry_result=e_res,
            trade_plan=t_plan,
            risk_decision=r_dec,
            order_intent=intent,
            execution_response=None,
            reasons=("BROKER_TIMEOUT_RECONCILE_REQUIRED",),
        )

    if resp.status == "FILLED":
        store.update_order_outcome(
            client_order_id=intent.client_order_id,
            status="FILLED",
            broker_ticket=resp.broker_ticket,
            filled_qty=resp.filled_qty,
            reservation_status="COMMITTED",
            reason="filled",
            event_time=ctx.decision_time,
        )
        final_status = "EXECUTED"
    else:
        store.update_order_outcome(
            client_order_id=intent.client_order_id,
            status="FAILED",
            broker_ticket=resp.broker_ticket,
            filled_qty=0.0,
            reservation_status="RELEASED",
            reason=resp.message,
            event_time=ctx.decision_time,
        )
        final_status = "REJECTED_BY_BROKER"

    return VerticalSliceOutcome(
        status=final_status,
        regime_result=r_res,
        value_result=v_res,
        structure_result=s_res,
        location_result=l_res,
        candle_result=c_res,
        entry_result=e_res,
        trade_plan=t_plan,
        risk_decision=r_dec,
        order_intent=intent,
        execution_response=resp,
        reasons=tuple(r.code for r in r_dec.reasons),
    )


def reconcile_unresolved(
    store: SQLiteOrderStore,
    execution_port: ExecutionPort,
    now,
) -> int:
    """Reconcile PENDING_SUBMIT / SUBMITTED / UNKNOWN_TIMEOUT via query_order()."""
    reconciled = 0
    for row in store.list_unresolved_orders():
        queried = execution_port.query_order(row["client_order_id"])
        if queried is None:
            continue
        if queried.status == "FILLED":
            store.update_order_outcome(
                client_order_id=row["client_order_id"],
                status="FILLED",
                broker_ticket=queried.broker_ticket,
                filled_qty=queried.filled_qty,
                reservation_status="COMMITTED",
                reason="reconciled_fill",
                event_time=now,
            )
            reconciled += 1
        elif queried.status == "REJECTED":
            store.update_order_outcome(
                client_order_id=row["client_order_id"],
                status="FAILED",
                broker_ticket=queried.broker_ticket,
                filled_qty=0.0,
                reservation_status="RELEASED",
                reason="reconciled_reject",
                event_time=now,
            )
            reconciled += 1
    return reconciled
