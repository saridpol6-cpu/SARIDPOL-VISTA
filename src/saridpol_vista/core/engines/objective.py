"""Engine 07 — Objective & Trade Management (PHASE 3, DEC-03 Option A).

Implements deterministic pre-trade planning (`plan`) with strict no-double-
counting cost precedence and position management (`manage`) with monotonic stop
guard, volume_step partial-close rounding, and same-bar stop-first tie-break.
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass

from ..models import Reason
from ..types import EPS

ENGINE_ID = "E07"
ENGINE_VERSION = "1.0.0"


@dataclass(frozen=True)
class TargetLevel:
    rank: int
    kind: str  # structural | risk_multiple
    price: float
    r_multiple: float
    fraction: float


@dataclass(frozen=True)
class TradeCosts:
    spread_cost: float
    slippage_cost: float
    commission_cost: float
    total_cost: float
    cost_source: str


@dataclass(frozen=True)
class TradePlan:
    plan_id: str
    candidate_id: str
    symbol: str
    side: str
    entry_reference_price: float
    initial_stop: float
    invalidation_rule: str
    risk_distance: float
    targets: tuple[TargetLevel, ...]
    expected_reward: float
    rr_ratio: float
    costs: TradeCosts
    net_rr: float
    remaining_target_distance: float
    time_exit_at_bar: int
    valid: bool
    reasons: tuple[Reason, ...]


@dataclass(frozen=True)
class PositionState:
    position_id: str
    setup_id: str
    plan_id: str
    symbol: str
    side: str
    requested_qty: float
    filled_qty: float
    remaining_qty: float
    entry_fill_price: float
    initial_stop: float
    active_stop: float
    highest_favorable_price: float
    lowest_adverse_price: float
    realized_r: float
    executed_partial_stages: tuple[int, ...]
    breakeven_applied: bool
    trailing_active: bool
    bars_held: int
    status: str  # OPEN | BREAKEVEN_SET | PARTIALLY_CLOSED | TRAILING | CLOSED


@dataclass(frozen=True)
class ManagementDecision:
    action: str  # hold | move_stop | take_partial | close | structure_exit | time_exit
    new_stop: float | None
    close_qty: float
    stage_index: int | None
    reasons: tuple[Reason, ...]


def _round_to_step(value: float, step: float, mode: str = "floor") -> float:
    if step <= EPS:
        return value
    scaled = value / step
    if mode == "ceil":
        return round(math.ceil(scaled - 1e-12) * step, 10)
    return round(math.floor(scaled + 1e-12) * step, 10)


def compute_costs(
    spec,
    mode: str,
    spread_current: float | None,
    objective_cfg,
    backtest_cfg=None,
) -> tuple[TradeCosts | None, Reason | None]:
    """DEC-03 Option A no-double-counting cost precedence (per 1.0 lot)."""
    point_size = getattr(spec, "point_size", None)
    value_per_unit = float(getattr(spec, "value_per_price_unit", 0.0))
    if value_per_unit <= EPS:
        return None, Reason(
            "OBJECTIVE_INVALID_SPEC",
            "value_per_price_unit ไม่ถูกต้อง",
            "invalid value_per_price_unit on SymbolSpec",
            "block",
        )

    # 1. Spread: live MarketContext.spread.current; backtest fallback ONLY in backtest mode
    if spread_current is not None:
        spread_price = float(spread_current)
        spread_src = "market_spread"
    elif mode == "backtest" and backtest_cfg is not None:
        if point_size is None or point_size <= EPS:
            return None, Reason(
                "OBJECTIVE_MISSING_DIGITS",
                "ไม่มีค่า digits/point_size สำหรับแปลง spread_points",
                "SymbolSpec.digits/point_size missing for spread_points conversion",
                "block",
            )
        spread_price = float(getattr(backtest_cfg, "spread_points", 0)) * float(point_size)
        spread_src = "backtest_config"
    else:
        return None, Reason(
            "OBJECTIVE_MISSING_SPREAD",
            "ไม่มีข้อมูล spread ปัจจุบัน (fail closed)",
            "missing required live spread snapshot (fail closed)",
            "block",
        )

    # 2. Slippage: backtest_cfg in backtest mode, else objective_cfg (never both)
    if mode == "backtest" and backtest_cfg is not None:
        slippage_pts = float(getattr(backtest_cfg, "slippage_points", 0))
    else:
        slippage_pts = float(getattr(objective_cfg, "slippage_points", 0))
    if slippage_pts > 0 and (point_size is None or point_size <= EPS):
        return None, Reason(
            "OBJECTIVE_MISSING_DIGITS",
            "ไม่มีค่า digits/point_size สำหรับแปลง slippage_points",
            "SymbolSpec.digits/point_size missing for slippage_points conversion",
            "block",
        )
    slippage_price = slippage_pts * float(point_size or 0.0)

    # 3. Commission: backtest_cfg in backtest mode, else SymbolSpec.commission (never both)
    if mode == "backtest" and backtest_cfg is not None:
        commission_cost = float(getattr(backtest_cfg, "commission_per_lot", 0.0))
    else:
        comm_spec = getattr(spec, "commission", None)
        if comm_spec is None:
            commission_cost = 0.0
        elif comm_spec.model == "per_lot":
            mult = 2.0 if comm_spec.side == "per_side" else 1.0
            commission_cost = float(comm_spec.value) * mult
        else:
            commission_cost = 0.0  # percent commissions depend on notional fill price

    spread_cost = spread_price * value_per_unit
    slippage_cost = slippage_price * value_per_unit
    total = spread_cost + slippage_cost + commission_cost
    return (
        TradeCosts(
            spread_cost=round(spread_cost, 6),
            slippage_cost=round(slippage_cost, 6),
            commission_cost=round(commission_cost, 6),
            total_cost=round(total, 6),
            cost_source=spread_src,
        ),
        None,
    )


def plan(
    ctx,
    candidate,
    location,
    objective_cfg,
    management_cfg=None,
    backtest_cfg=None,
    entry_bar_index: int = 0,
    atr: float | None = None,
    max_risk_atr: float = 1.5,
) -> TradePlan:
    """Compute deterministic TradePlan with cost-aware net_rr."""
    spec = ctx.spec
    tick_size = float(getattr(spec, "tick_size", 0.01))
    value_per_unit = float(getattr(spec, "value_per_price_unit", 0.0))
    entry_price = float(candidate.entry_price)
    side = candidate.side
    stop_mode = "floor" if side == "buy" else "ceil"
    initial_stop = _round_to_step(float(candidate.invalidation_price), tick_size, mode=stop_mode)
    risk_distance = abs(entry_price - initial_stop)
    time_exit_bars = int(getattr(management_cfg, "time_exit_bars", 288)) if management_cfg else 288
    plan_id = "PLN-" + hashlib.sha256(
        f"{candidate.candidate_id}|{entry_price}|{initial_stop}".encode("utf-8")
    ).hexdigest()[:16]

    def _invalid(code: str, th: str, en: str, costs: TradeCosts | None = None) -> TradePlan:
        empty_costs = costs or TradeCosts(0.0, 0.0, 0.0, 0.0, "missing_blocked")
        return TradePlan(
            plan_id=plan_id,
            candidate_id=candidate.candidate_id,
            symbol=ctx.symbol,
            side=side,
            entry_reference_price=entry_price,
            initial_stop=initial_stop,
            invalidation_rule=f"close beyond {initial_stop}",
            risk_distance=risk_distance,
            targets=(),
            expected_reward=0.0,
            rr_ratio=0.0,
            costs=empty_costs,
            net_rr=0.0,
            remaining_target_distance=0.0,
            time_exit_at_bar=entry_bar_index + time_exit_bars,
            valid=False,
            reasons=(Reason(code, th, en, "block"),),
        )

    if side not in ("buy", "sell"):
        return _invalid("OBJECTIVE_INVALID_SIDE", "ทิศทางไม่ถูกต้อง", "invalid trade side")
    if (side == "buy" and initial_stop >= entry_price) or (side == "sell" and initial_stop <= entry_price):
        return _invalid("OBJECTIVE_INVALID_STOP", "ตำแหน่ง Stop Loss ไม่ถูกต้อง", "stop is on wrong side of entry")
    if risk_distance <= EPS:
        return _invalid("OBJECTIVE_ZERO_RISK", "ระยะความเสี่ยงเป็นศูนย์", "risk distance is zero")
    if atr is not None and atr > EPS and risk_distance > max_risk_atr * atr + EPS:
        return _invalid("OBJECTIVE_RISK_EXCEEDS_CAP", "ระยะความเสี่ยงเกินเพดาน ATR", "risk distance exceeds max_risk_atr")

    spread_current = getattr(getattr(ctx, "spread", None), "current", None)
    costs, cost_err = compute_costs(spec, ctx.mode, spread_current, objective_cfg, backtest_cfg)
    if cost_err is not None or costs is None:
        return _invalid(cost_err.code, cost_err.text_th, cost_err.text_en)

    target_model = str(getattr(objective_cfg, "target_model", "structural"))
    risk_multiples = tuple(getattr(objective_cfg, "risk_multiples", (1.0, 2.0, 3.0)))
    min_net_rr = float(getattr(objective_cfg, "min_net_rr", 1.5))
    target_mode = "floor" if side == "buy" else "ceil"

    targets: list[TargetLevel] = []
    if target_model in ("structural", "mixed") and location is not None:
        for z in getattr(location, "target_zones", ()) or ():
            if not z.active:
                continue
            mid = (float(z.lower_price) + float(z.upper_price)) / 2.0
            if (side == "buy" and mid > entry_price) or (side == "sell" and mid < entry_price):
                tp = _round_to_step(mid, tick_size, mode=target_mode)
                rm = abs(tp - entry_price) / risk_distance
                targets.append(TargetLevel(rank=0, kind="structural", price=tp, r_multiple=round(rm, 4), fraction=0.5))

    if target_model in ("risk_multiple", "mixed"):
        for mult in risk_multiples:
            raw_tp = entry_price + mult * risk_distance if side == "buy" else entry_price - mult * risk_distance
            tp = _round_to_step(raw_tp, tick_size, mode=target_mode)
            targets.append(TargetLevel(rank=0, kind="risk_multiple", price=tp, r_multiple=float(mult), fraction=0.5))

    targets.sort(key=lambda t: abs(t.price - entry_price))
    if not targets:
        return _invalid(
            "OBJECTIVE_NO_TARGET",
            "ไม่พบเป้าหมายราคาที่ใช้งานได้",
            "no valid target level available",
            costs=costs,
        )

    ranked = tuple(
        TargetLevel(rank=i + 1, kind=t.kind, price=t.price, r_multiple=t.r_multiple, fraction=t.fraction)
        for i, t in enumerate(targets)
    )
    primary = ranked[0]
    expected_reward = abs(primary.price - entry_price)
    rr_ratio = expected_reward / max(risk_distance, EPS)
    cost_price_eq = costs.total_cost / max(value_per_unit, EPS)
    net_rr = (expected_reward - cost_price_eq) / max(risk_distance + cost_price_eq, EPS)

    if net_rr < min_net_rr:
        return _invalid(
            "OBJECTIVE_NET_RR_TOO_LOW",
            f"Net R:R ({net_rr:.2f}) ต่ำกว่าเกณฑ์ขั้นต่ำ ({min_net_rr:.2f})",
            f"net R:R ({net_rr:.2f}) is below minimum ({min_net_rr:.2f})",
            costs=costs,
        )

    return TradePlan(
        plan_id=plan_id,
        candidate_id=candidate.candidate_id,
        symbol=ctx.symbol,
        side=side,
        entry_reference_price=entry_price,
        initial_stop=initial_stop,
        invalidation_rule=f"close beyond {initial_stop}",
        risk_distance=round(risk_distance, 6),
        targets=ranked,
        expected_reward=round(expected_reward, 6),
        rr_ratio=round(rr_ratio, 4),
        costs=costs,
        net_rr=round(net_rr, 4),
        remaining_target_distance=round(expected_reward, 6),
        time_exit_at_bar=entry_bar_index + time_exit_bars,
        valid=True,
        reasons=(
            Reason(
                "OBJECTIVE_PLAN_VALID",
                f"แผนการเทรดผ่านเกณฑ์ (Net R:R {net_rr:.2f})",
                f"trade plan valid (net R:R {net_rr:.2f})",
            ),
        ),
    )


def manage(
    bar,
    position: PositionState,
    trade_plan: TradePlan,
    spec,
    management_cfg,
    structure_invalidated: bool = False,
) -> ManagementDecision:
    """Deterministic closed-bar position management with stop-first tie-break."""
    if position.status == "CLOSED" or position.remaining_qty <= EPS:
        return ManagementDecision("hold", None, 0.0, None, (Reason("MGMT_CLOSED", "สถานะปิดแล้ว", "position closed"),))

    tick_size = float(getattr(spec, "tick_size", 0.01))
    vol_step = float(getattr(spec, "volume_step", 0.01))
    vol_min = float(getattr(spec, "volume_min", 0.01))
    risk_dist = max(abs(position.entry_fill_price - position.initial_stop), EPS)
    side = position.side

    # 1. Same-bar stop vs target tie-break: ALWAYS stop-first (conservative worst-case, DEC-08)
    stop_hit = bar.low <= position.active_stop if side == "buy" else bar.high >= position.active_stop
    if stop_hit:
        return ManagementDecision(
            action="close",
            new_stop=position.active_stop,
            close_qty=position.remaining_qty,
            stage_index=None,
            reasons=(Reason("MGMT_STOP_HIT", "ราคาแตะ Stop Loss (stop-first)", "stop loss hit (stop-first tie-break)"),),
        )

    # 2. Structure invalidation exit
    if bool(getattr(management_cfg, "structure_exit", True)) and structure_invalidated:
        return ManagementDecision(
            action="structure_exit",
            new_stop=None,
            close_qty=position.remaining_qty,
            stage_index=None,
            reasons=(Reason("MGMT_STRUCTURE_EXIT", "โครงสร้างถูกยกเลิก ปิดสถานะ", "structure invalidated; exiting"),),
        )

    # 3. Time exit
    time_exit_bars = int(getattr(management_cfg, "time_exit_bars", 288))
    if position.bars_held >= time_exit_bars:
        return ManagementDecision(
            action="time_exit",
            new_stop=None,
            close_qty=position.remaining_qty,
            stage_index=None,
            reasons=(Reason("MGMT_TIME_EXIT", "ครบกำหนดเวลาถือครอง", "time exit limit reached"),),
        )

    # Compute current R at bar close
    current_r = (
        (float(bar.close) - position.entry_fill_price) / risk_dist
        if side == "buy"
        else (position.entry_fill_price - float(bar.close)) / risk_dist
    )

    # 4. Partial close stages (idempotent by stage_index)
    stages = tuple(getattr(management_cfg, "partial_close", ()) or ())
    for idx, stage in enumerate(stages):
        if idx in position.executed_partial_stages:
            continue
        if current_r >= float(stage["at_r"]):
            raw_qty = min(position.filled_qty * float(stage["fraction"]), position.remaining_qty)
            close_qty = _round_to_step(raw_qty, vol_step, mode="floor")
            if close_qty < vol_min - 1e-12:
                continue
            remainder = round(position.remaining_qty - close_qty, 10)
            if 0 < remainder < vol_min - 1e-12:
                close_qty = position.remaining_qty
            return ManagementDecision(
                action="take_partial",
                new_stop=None,
                close_qty=close_qty,
                stage_index=idx,
                reasons=(
                    Reason(
                        "MGMT_PARTIAL_CLOSE",
                        f"ปิดทำกำไรบางส่วน {close_qty} ที่ {current_r:.2f}R",
                        f"partial close {close_qty} at {current_r:.2f}R",
                    ),
                ),
            )

    # 5. Monotonic stop updates (breakeven & trailing never widen risk)
    candidate_stop: float | None = None
    be_r = float(getattr(management_cfg, "breakeven_at_r", 1.0))
    if not position.breakeven_applied and current_r >= be_r:
        be_stop = _round_to_step(position.entry_fill_price, tick_size, mode="floor" if side == "buy" else "ceil")
        candidate_stop = be_stop

    trail_start = float(getattr(management_cfg, "trail_start_r", 1.5))
    trail_dist = float(getattr(management_cfg, "trail_distance_r", 0.5))
    if current_r >= trail_start:
        raw_trail = (
            float(bar.close) - trail_dist * risk_dist
            if side == "buy"
            else float(bar.close) + trail_dist * risk_dist
        )
        trail_stop = _round_to_step(raw_trail, tick_size, mode="floor" if side == "buy" else "ceil")
        if candidate_stop is None:
            candidate_stop = trail_stop
        elif side == "buy":
            candidate_stop = max(candidate_stop, trail_stop)
        else:
            candidate_stop = min(candidate_stop, trail_stop)

    if candidate_stop is not None:
        stricter = (
            candidate_stop > position.active_stop + 1e-12
            if side == "buy"
            else candidate_stop < position.active_stop - 1e-12
        )
        if stricter:
            return ManagementDecision(
                action="move_stop",
                new_stop=candidate_stop,
                close_qty=0.0,
                stage_index=None,
                reasons=(
                    Reason(
                        "MGMT_MOVE_STOP",
                        f"เลื่อน Stop Loss เพื่อลดความเสี่ยงเป็น {candidate_stop:.2f}",
                        f"tightened stop loss to {candidate_stop:.2f}",
                    ),
                ),
            )

    return ManagementDecision("hold", None, 0.0, None, (Reason("MGMT_HOLD", "ถือสถานะต่อ", "hold position"),))
