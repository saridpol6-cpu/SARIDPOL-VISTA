"""Engine 08 — Portfolio Risk Supervisor (PHASE 3, DEC-04 Option A).

Highest-authority risk gate. Evaluates all 12 documented gates in exact order
(docs/state-machines.md §4). First failure stops evaluation immediately and
fails closed for any missing, stale, or invalid risk-critical input.
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

from ..core.models import Reason
from ..core.types import EPS

ENGINE_ID = "E08"
ENGINE_VERSION = "1.0.0"


@dataclass(frozen=True)
class OrderIntent:
    intent_id: str
    setup_id: str
    plan_id: str
    client_order_id: str
    symbol: str
    side: str
    entry_price: float
    stop_price: float
    target_price: float | None
    net_rr: float
    spread_price: float | None
    atr: float
    decision_time: datetime
    config_hash: str
    correlation_group: str = ""


@dataclass(frozen=True)
class PortfolioState:
    equity: float
    balance: float
    daily_realized_pnl: float
    daily_unrealized_pnl: float
    daily_high_equity: float
    peak_equity: float
    open_positions_count: int
    active_reservations_count: int
    open_exposure_pct: float
    correlated_exposure_pct: float
    open_portfolio_risk_pct: float
    recent_order_keys: Mapping[str, datetime]
    session_open: bool
    emergency_stop: bool
    health_state: str  # READY | DEGRADED | RECONCILING | STARTING | SHUTTING_DOWN


@dataclass(frozen=True)
class RiskDecision:
    approved: bool
    failed_checks: tuple[str, ...]
    position_size: float | None
    risk_amount: float | None
    reservation_id: str | None
    limit_snapshot: Mapping[str, float]
    reasons: tuple[Reason, ...]
    decided_at: datetime


def _floor_step(value: float, step: float) -> float:
    if step <= EPS:
        return 0.0
    return round(math.floor((value / step) + 1e-12) * step, 10)


def authorize(
    intent: OrderIntent,
    portfolio: PortfolioState,
    spec,
    cfg,
    min_net_rr: float = 1.5,
) -> RiskDecision:
    """Evaluate all 12 risk gates in exact state-machines.md §4 order."""
    limits: dict[str, float] = {
        "risk_per_trade_pct": float(getattr(cfg, "risk_per_trade_pct", 0.5)),
        "max_daily_loss_pct": float(getattr(cfg, "max_daily_loss_pct", 2.0)),
        "max_daily_drawdown_pct": float(getattr(cfg, "max_daily_drawdown_pct", 3.0)),
        "max_total_drawdown_pct": float(getattr(cfg, "max_total_drawdown_pct", 10.0)),
        "max_open_positions": float(getattr(cfg, "max_open_positions", 1)),
        "max_aggregate_exposure_pct": float(getattr(cfg, "max_aggregate_exposure_pct", 20.0)),
        "max_correlated_exposure_pct": float(getattr(cfg, "max_correlated_exposure_pct", 10.0)),
        "max_portfolio_risk_pct": float(getattr(cfg, "max_portfolio_risk_pct", 1.5)),
        "max_spread_atr": float(getattr(cfg, "max_spread_atr", 0.15)),
        "duplicate_order_window_s": float(getattr(cfg, "duplicate_order_window_s", 30)),
    }

    def _reject(code: str, th: str, en: str) -> RiskDecision:
        return RiskDecision(
            approved=False,
            failed_checks=(code,),
            position_size=None,
            risk_amount=None,
            reservation_id=None,
            limit_snapshot=limits,
            reasons=(Reason(code, th, en, "block"),),
            decided_at=intent.decision_time,
        )

    # Gate 1: RISK_EMERGENCY_STOP (also blocks non-READY system health)
    if bool(getattr(cfg, "emergency_stop", False)) or portfolio.emergency_stop or portfolio.health_state != "READY":
        return _reject(
            "RISK_EMERGENCY_STOP",
            f"หยุดฉุกเฉินหรือระบบไม่พร้อม ({portfolio.health_state})",
            f"emergency stop active or system health is {portfolio.health_state}",
        )

    # Gate 2: RISK_DUPLICATE_ORDER
    dup_window = limits["duplicate_order_window_s"]
    if intent.client_order_id in portfolio.recent_order_keys:
        return _reject(
            "RISK_DUPLICATE_ORDER",
            "พบ client_order_id ซ้ำ",
            f"duplicate client_order_id: {intent.client_order_id}",
        )
    for key, ts in portfolio.recent_order_keys.items():
        if key.startswith(f"{intent.symbol}:{intent.side}:"):
            if abs((intent.decision_time - ts).total_seconds()) < dup_window:
                return _reject(
                    "RISK_DUPLICATE_ORDER",
                    "ส่งคำสั่งซ้ำภายในหน้าต่างเวลาป้องกัน",
                    f"duplicate order inside {dup_window}s window",
                )

    # Gate 3: MARKET_SESSION_CLOSED
    if not portfolio.session_open:
        return _reject("MARKET_SESSION_CLOSED", "ตลาดปิดทำการ", "market session is closed")

    # Gate 4: SPREAD_TOO_WIDE (missing spread fails closed!)
    if intent.spread_price is None or intent.atr <= EPS:
        return _reject("SPREAD_TOO_WIDE", "ไม่มีข้อมูล spread หรือ ATR (fail closed)", "missing spread or ATR (fail closed)")
    if (intent.spread_price / intent.atr) > limits["max_spread_atr"]:
        return _reject(
            "SPREAD_TOO_WIDE",
            f"สเปรดกว้างเกินเกณฑ์ ({intent.spread_price / intent.atr:.3f} ATR)",
            f"spread exceeds max_spread_atr ({intent.spread_price / intent.atr:.3f} > {limits['max_spread_atr']})",
        )

    # Pre-sizing validation (fail closed on missing/invalid equity, stop, net_rr)
    if portfolio.equity <= 0 or not math.isfinite(portfolio.equity):
        return _reject("RISK_PER_TRADE_EXCEEDED", "equity ไม่ถูกต้อง (fail closed)", "invalid portfolio equity")
    if intent.stop_price <= 0 or abs(intent.entry_price - intent.stop_price) <= EPS:
        return _reject("RISK_PER_TRADE_EXCEEDED", "ไม่มี Stop Loss หรือระยะเสี่ยงเป็นศูนย์", "missing/zero stop distance")
    if intent.net_rr < min_net_rr:
        return _reject("RISK_PER_TRADE_EXCEEDED", "Net R:R ต่ำกว่าเกณฑ์ขั้นต่ำ", f"net_rr {intent.net_rr:.2f} < {min_net_rr:.2f}")

    # Gate 5: RISK_PER_TRADE_EXCEEDED (sizing rounded down to volume_step)
    value_per_unit = float(getattr(spec, "value_per_price_unit", 0.0))
    vol_step = float(getattr(spec, "volume_step", 0.0))
    vol_min = float(getattr(spec, "volume_min", 0.0))
    vol_max = float(getattr(spec, "volume_max", 0.0))
    if value_per_unit <= EPS or vol_step <= EPS or vol_min <= EPS:
        return _reject("RISK_PER_TRADE_EXCEEDED", "SymbolSpec ไม่สมบูรณ์ (fail closed)", "invalid SymbolSpec sizing metadata")

    risk_distance = abs(intent.entry_price - intent.stop_price)
    max_risk_money = portfolio.equity * (limits["risk_per_trade_pct"] / 100.0)
    raw_size = max_risk_money / (risk_distance * value_per_unit)
    size = min(_floor_step(raw_size, vol_step), vol_max)
    if size < vol_min - 1e-12:
        return _reject(
            "RISK_PER_TRADE_EXCEEDED",
            f"ขนาดสถานะที่คำนวณได้ ({size}) ต่ำกว่า volume_min ({vol_min})",
            f"calculated size {size} below volume_min {vol_min}",
        )
    actual_risk_money = size * risk_distance * value_per_unit
    actual_risk_pct = (actual_risk_money / portfolio.equity) * 100.0
    if actual_risk_pct > limits["risk_per_trade_pct"] + 1e-9:
        return _reject(
            "RISK_PER_TRADE_EXCEEDED",
            f"ความเสี่ยงต่อไม้ ({actual_risk_pct:.2f}%) เกินเพดาน",
            f"risk per trade {actual_risk_pct:.2f}% exceeds limit",
        )

    # Gate 6: DAILY_LOSS_LIMIT
    daily_loss_pct = max(0.0, -portfolio.daily_realized_pnl / portfolio.equity * 100.0)
    if daily_loss_pct >= limits["max_daily_loss_pct"]:
        return _reject(
            "DAILY_LOSS_LIMIT",
            f"ขาดทุนรายวัน ({daily_loss_pct:.2f}%) แตะเพดาน",
            f"daily loss {daily_loss_pct:.2f}% >= {limits['max_daily_loss_pct']}%",
        )

    # Gate 7: DAILY_DRAWDOWN_LIMIT
    if portfolio.daily_high_equity <= 0:
        return _reject("DAILY_DRAWDOWN_LIMIT", "ไม่มีฐาน daily_high_equity (fail closed)", "missing daily_high_equity baseline")
    daily_dd_pct = max(0.0, (portfolio.daily_high_equity - portfolio.equity) / portfolio.daily_high_equity * 100.0)
    if daily_dd_pct >= limits["max_daily_drawdown_pct"]:
        return _reject(
            "DAILY_DRAWDOWN_LIMIT",
            f"Drawdown รายวัน ({daily_dd_pct:.2f}%) แตะเพดาน",
            f"daily drawdown {daily_dd_pct:.2f}% >= {limits['max_daily_drawdown_pct']}%",
        )

    # Gate 8: MAX_DRAWDOWN_LIMIT
    if portfolio.peak_equity <= 0:
        return _reject("MAX_DRAWDOWN_LIMIT", "ไม่มีฐาน peak_equity (fail closed)", "missing peak_equity baseline")
    total_dd_pct = max(0.0, (portfolio.peak_equity - portfolio.equity) / portfolio.peak_equity * 100.0)
    if total_dd_pct >= limits["max_total_drawdown_pct"]:
        return _reject(
            "MAX_DRAWDOWN_LIMIT",
            f"Drawdown รวม ({total_dd_pct:.2f}%) แตะเพดาน",
            f"total drawdown {total_dd_pct:.2f}% >= {limits['max_total_drawdown_pct']}%",
        )

    # Gate 9: MAX_OPEN_POSITIONS (includes active risk reservations)
    if (portfolio.open_positions_count + portfolio.active_reservations_count) >= int(limits["max_open_positions"]):
        return _reject(
            "MAX_OPEN_POSITIONS",
            "จำนวนสถานะเปิด/ที่จองไว้เต็มเพดานแล้ว",
            "max open positions/reservations reached",
        )

    # Gate 10: AGGREGATE_EXPOSURE_LIMIT
    contract_size = float(getattr(spec, "contract_size", 1.0))
    new_notional_pct = (size * intent.entry_price * contract_size / portfolio.equity) * 100.0
    if (portfolio.open_exposure_pct + new_notional_pct) > limits["max_aggregate_exposure_pct"] + 1e-9:
        return _reject(
            "AGGREGATE_EXPOSURE_LIMIT",
            "มูลค่าเปิดรวมเกินเพดาน",
            "aggregate exposure limit exceeded",
        )

    # Gate 11: CORRELATED_EXPOSURE_LIMIT (conservative: count new notional in group)
    if (portfolio.correlated_exposure_pct + new_notional_pct) > limits["max_correlated_exposure_pct"] + 1e-9:
        return _reject(
            "CORRELATED_EXPOSURE_LIMIT",
            "ความเสี่ยงกลุ่มสัมพันธ์เกินเพดาน",
            "correlated exposure limit exceeded",
        )

    # Gate 12: PORTFOLIO_RISK_LIMIT
    if (portfolio.open_portfolio_risk_pct + actual_risk_pct) > limits["max_portfolio_risk_pct"] + 1e-9:
        return _reject(
            "PORTFOLIO_RISK_LIMIT",
            "ความเสี่ยงรวมของพอร์ตเกินเพดาน",
            "portfolio risk limit exceeded",
        )

    res_id = "RES-" + hashlib.sha256(
        f"{intent.client_order_id}|{intent.decision_time.isoformat()}".encode("utf-8")
    ).hexdigest()[:16]
    return RiskDecision(
        approved=True,
        failed_checks=(),
        position_size=size,
        risk_amount=round(actual_risk_money, 6),
        reservation_id=res_id,
        limit_snapshot=limits,
        reasons=(
            Reason(
                "RISK_APPROVED",
                f"ผ่านเกณฑ์ความเสี่ยงครบ 12 ข้อ (size={size}, risk={actual_risk_pct:.2f}%)",
                f"all 12 risk gates passed (size={size}, risk={actual_risk_pct:.2f}%)",
            ),
        ),
        decided_at=intent.decision_time,
    )
