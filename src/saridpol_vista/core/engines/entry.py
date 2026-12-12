"""Engine 06 — Entry Intelligence (PHASE 3, DEC-02 Option A).

Implements all nine documented Mode A / Mode B trigger predicates as pure,
deterministic closed-bar functions. All numeric thresholds are provisional
research defaults (docs/phase-3-owner-decision-brief-r07.md DEC-02), NOT
validated trading parameters.

Rules:
- Closed bars only (available_time <= decision_time). Forming bar never used.
- Entry reference price is always raw bar close (never Heikin-Ashi, INV-08).
- Entry mode is immutable once an EntryCandidate is created (INV-09).
- Invalidation zones never enable an entry; only Location.entry_eligible does.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime

from ..indicators.series import atr_series
from ..indicators.sessions import session_key
from ..models import (
    EngineResult,
    MarketContext,
    Reason,
    input_snapshot_id,
    select_view,
    usable_bars,
)
from ..types import EPS
from .structure import detect_swings

ENGINE_ID = "E06"
ENGINE_VERSION = "1.0.0"

MODE_A_PRIORITY = ("sweep_then_close_back", "micro_shift", "failed_continuation", "tight_invalidation")
MODE_B_PRIORITY = (
    "box_break_retest",
    "micro_break",
    "momentum_confirm",
    "first_directional",
    "session_open",
)
VALID_MODES = ("A_proactive", "B_confirmed")


@dataclass(frozen=True)
class TriggerHit:
    trigger_type: str
    mode: str
    side: str
    bar_close_time: datetime
    trigger_price: float
    invalidation_price: float
    metrics: tuple[tuple[str, float], ...]
    reasons: tuple[Reason, ...]


@dataclass(frozen=True)
class EntryCandidate:
    candidate_id: str
    setup_id: str
    mode: str
    side: str
    setup_family: str
    trigger_type: str
    trigger_time: datetime
    confirmation_time: datetime
    entry_price: float
    invalidation_price: float
    location_zone_id: str
    confidence: float
    expires_at_bar_index: int
    evidence: tuple[Reason, ...]


@dataclass(frozen=True)
class EntryResult(EngineResult):
    timeframe: str
    mode: str
    status: str  # TRIGGERED | WAIT | NO_TRADE | EXPIRED
    candidate: EntryCandidate | None
    triggers_evaluated: tuple[str, ...]
    triggers_fired: tuple[TriggerHit, ...]


def _make_id(prefix: str, *parts: object) -> str:
    digest = hashlib.sha256("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()[:16]
    return f"{prefix}-{digest}"


def _side_from_direction(direction: str) -> str:
    if direction == "up":
        return "buy"
    if direction == "down":
        return "sell"
    return "none"


def _risk_within_cap(entry_price: float, invalidation_price: float, atr: float, max_risk_atr: float) -> bool:
    if atr <= EPS or max_risk_atr <= 0:
        return False
    dist = abs(entry_price - invalidation_price)
    return dist > EPS and dist <= max_risk_atr * atr


# -- 9 pure deterministic trigger predicates (DEC-02 Option A) -------------


def trigger_sweep_then_close_back(
    bars,
    side: str,
    structure,
    atr: float,
    max_risk_atr: float,
) -> TriggerHit | None:
    """Mode A: sweep beyond confirmed swing level with close back inside."""
    if not bars or side not in ("buy", "sell") or structure is None:
        return None
    last = bars[-1]
    events = tuple(getattr(structure, "events", ()) or ())
    matching = [
        ev for ev in events
        if ev.kind == "SWEEP" and ev.event_time == last.close_time
        and ((side == "buy" and ev.direction == "down") or (side == "sell" and ev.direction == "up"))
    ]
    if not matching:
        return None
    ev = matching[-1]
    if side == "buy":
        inv = float(last.low)
        if not (last.low < ev.level and last.close > ev.level):
            return None
    else:
        inv = float(last.high)
        if not (last.high > ev.level and last.close < ev.level):
            return None
    if not _risk_within_cap(float(last.close), inv, atr, max_risk_atr):
        return None
    return TriggerHit(
        trigger_type="sweep_then_close_back",
        mode="A_proactive",
        side=side,
        bar_close_time=last.close_time,
        trigger_price=float(last.close),
        invalidation_price=inv,
        metrics=(("sweep_level", float(ev.level)), ("atr", float(atr))),
        reasons=(
            Reason(
                "ENTRY_SWEEP_CLOSE_BACK",
                f"กวาดสภาพคล่องที่ {ev.level:.2f} แล้วปิดกลับเข้ามา",
                f"liquidity sweep at {ev.level:.2f} closed back inside",
            ),
        ),
    )


def trigger_micro_shift(
    bars,
    side: str,
    swing_strength: int,
    atr: float,
    max_risk_atr: float,
) -> TriggerHit | None:
    """Mode A: close breaks last confirmed micro swing in trade direction."""
    if side not in ("buy", "sell") or len(bars) < 2 * swing_strength + 3:
        return None
    swings = detect_swings(bars, max(1, swing_strength))
    target_kind = "high" if side == "buy" else "low"
    opp_kind = "low" if side == "buy" else "high"
    ref = next((s for s in reversed(swings) if s.kind == target_kind and s.bar_index < len(bars) - 1), None)
    opp = next((s for s in reversed(swings) if s.kind == opp_kind and s.bar_index < len(bars) - 1), None)
    if ref is None or opp is None:
        return None
    last = bars[-1]
    if ref.confirmation_time > last.close_time or opp.confirmation_time > last.close_time:
        return None
    crossed = last.close > ref.price if side == "buy" else last.close < ref.price
    if not crossed:
        return None
    if not _risk_within_cap(float(last.close), float(opp.price), atr, max_risk_atr):
        return None
    return TriggerHit(
        trigger_type="micro_shift",
        mode="A_proactive",
        side=side,
        bar_close_time=last.close_time,
        trigger_price=float(last.close),
        invalidation_price=float(opp.price),
        metrics=(("ref_swing", float(ref.price)), ("opp_swing", float(opp.price))),
        reasons=(
            Reason(
                "ENTRY_MICRO_SHIFT",
                f"โครงสร้างย่อยเปลี่ยนทิศทะลุ {ref.price:.2f}",
                f"micro structure shifted beyond {ref.price:.2f}",
            ),
        ),
    )


def trigger_failed_continuation(
    bars,
    side: str,
    body_ratio: float,
    max_body_ratio: float,
    atr: float,
    max_risk_atr: float,
) -> TriggerHit | None:
    """Mode A: counter-trend push loses body strength and fails to extend."""
    if side not in ("buy", "sell") or len(bars) < 3:
        return None
    prev, last = bars[-2], bars[-1]
    if body_ratio >= max_body_ratio:
        return None
    if side == "buy":
        failed = last.low >= prev.low and last.close > prev.close
        inv = float(min(prev.low, last.low))
    else:
        failed = last.high <= prev.high and last.close < prev.close
        inv = float(max(prev.high, last.high))
    if not failed or not _risk_within_cap(float(last.close), inv, atr, max_risk_atr):
        return None
    return TriggerHit(
        trigger_type="failed_continuation",
        mode="A_proactive",
        side=side,
        bar_close_time=last.close_time,
        trigger_price=float(last.close),
        invalidation_price=inv,
        metrics=(("body_ratio", float(body_ratio)), ("max_body_ratio", float(max_body_ratio))),
        reasons=(
            Reason(
                "ENTRY_FAILED_CONTINUATION",
                f"แรงดันสวนทางหมดแรง (body_ratio {body_ratio:.2f} < {max_body_ratio:.2f})",
                f"counter-trend continuation failed (body_ratio {body_ratio:.2f} < {max_body_ratio:.2f})",
            ),
        ),
    )


def trigger_tight_invalidation(
    bars,
    side: str,
    invalidation_price: float,
    atr: float,
    max_risk_atr: float,
) -> TriggerHit | None:
    """Mode A: entry price is within max_risk_atr of the zone invalidation."""
    if side not in ("buy", "sell") or not bars:
        return None
    last = bars[-1]
    entry_price = float(last.close)
    if side == "buy" and not (entry_price > invalidation_price):
        return None
    if side == "sell" and not (entry_price < invalidation_price):
        return None
    if not _risk_within_cap(entry_price, invalidation_price, atr, max_risk_atr):
        return None
    risk_atr = abs(entry_price - invalidation_price) / max(atr, EPS)
    return TriggerHit(
        trigger_type="tight_invalidation",
        mode="A_proactive",
        side=side,
        bar_close_time=last.close_time,
        trigger_price=entry_price,
        invalidation_price=float(invalidation_price),
        metrics=(("risk_atr", round(risk_atr, 6)), ("max_risk_atr", float(max_risk_atr))),
        reasons=(
            Reason(
                "ENTRY_TIGHT_INVALIDATION",
                f"ระยะยกเลิกแคบ ({risk_atr:.2f} ATR <= {max_risk_atr:.2f} ATR)",
                f"tight invalidation distance ({risk_atr:.2f} ATR <= {max_risk_atr:.2f} ATR)",
            ),
        ),
    )


def trigger_first_directional(
    bars,
    side: str,
    candle,
    body_threshold: float,
    invalidation_price: float,
    atr: float,
    max_risk_atr: float,
) -> TriggerHit | None:
    """Mode B: first closed HA bar flipping into trend direction with strong body."""
    if side not in ("buy", "sell") or not bars or candle is None or not candle.valid:
        return None
    ha_bars = tuple(getattr(candle, "ha_bars", ()) or ())
    if len(ha_bars) < 2:
        return None
    expected_dir = 1 if side == "buy" else -1
    prev_dir = int(ha_bars[-2].direction)
    curr_dir = int(candle.direction)
    if curr_dir != expected_dir or prev_dir == expected_dir:
        return None
    if float(candle.body_ratio) < body_threshold:
        return None
    last = bars[-1]
    if not _risk_within_cap(float(last.close), invalidation_price, atr, max_risk_atr):
        return None
    return TriggerHit(
        trigger_type="first_directional",
        mode="B_confirmed",
        side=side,
        bar_close_time=last.close_time,
        trigger_price=float(last.close),  # raw bar close, NEVER HA price (INV-08)
        invalidation_price=float(invalidation_price),
        metrics=(("body_ratio", float(candle.body_ratio)), ("threshold", float(body_threshold))),
        reasons=(
            Reason(
                "ENTRY_FIRST_DIRECTIONAL",
                "แท่ง HA ปิดเปลี่ยนทิศทางแรกพร้อมเนื้อแท่งแข็งแรง",
                "first directional HA closed bar with strong body",
            ),
        ),
    )


def trigger_momentum_confirm(
    bars,
    side: str,
    candle,
    momentum_threshold: float,
    invalidation_price: float,
    atr: float,
    max_risk_atr: float,
) -> TriggerHit | None:
    """Mode B: normalized HA momentum exceeds threshold in trade direction."""
    if side not in ("buy", "sell") or not bars or candle is None or not candle.valid:
        return None
    mom = candle.momentum
    if mom is None:
        return None
    aligned = mom >= momentum_threshold if side == "buy" else mom <= -momentum_threshold
    if not aligned:
        return None
    last = bars[-1]
    if not _risk_within_cap(float(last.close), invalidation_price, atr, max_risk_atr):
        return None
    return TriggerHit(
        trigger_type="momentum_confirm",
        mode="B_confirmed",
        side=side,
        bar_close_time=last.close_time,
        trigger_price=float(last.close),
        invalidation_price=float(invalidation_price),
        metrics=(("momentum", float(mom)), ("threshold", float(momentum_threshold))),
        reasons=(
            Reason(
                "ENTRY_MOMENTUM_CONFIRM",
                f"โมเมนตัมยืนยันทิศทาง ({mom:+.2f})",
                f"momentum confirmed direction ({mom:+.2f})",
            ),
        ),
    )


def trigger_micro_break(
    bars,
    side: str,
    swing_strength: int,
    invalidation_price: float,
    atr: float,
    max_risk_atr: float,
) -> TriggerHit | None:
    """Mode B: close breaks confirmed micro swing high/low with zone stop."""
    if side not in ("buy", "sell") or len(bars) < 2 * swing_strength + 3:
        return None
    swings = detect_swings(bars, max(1, swing_strength))
    target_kind = "high" if side == "buy" else "low"
    ref = next((s for s in reversed(swings) if s.kind == target_kind and s.bar_index < len(bars) - 1), None)
    if ref is None:
        return None
    last = bars[-1]
    if ref.confirmation_time > last.close_time:
        return None
    crossed = last.close > ref.price if side == "buy" else last.close < ref.price
    if not crossed:
        return None
    if not _risk_within_cap(float(last.close), invalidation_price, atr, max_risk_atr):
        return None
    return TriggerHit(
        trigger_type="micro_break",
        mode="B_confirmed",
        side=side,
        bar_close_time=last.close_time,
        trigger_price=float(last.close),
        invalidation_price=float(invalidation_price),
        metrics=(("micro_level", float(ref.price)),),
        reasons=(
            Reason(
                "ENTRY_MICRO_BREAK",
                f"ปิดทะลุระดับ swing ย่อยที่ยืนยันแล้ว ({ref.price:.2f})",
                f"closed beyond confirmed micro swing ({ref.price:.2f})",
            ),
        ),
    )


def trigger_box_break_retest(
    bars,
    side: str,
    lookback: int,
    box_max_atr: float,
    retest_tolerance_atr: float,
    atr: float,
    max_risk_atr: float,
) -> TriggerHit | None:
    """Mode B: tight consolidation box breaks on close, retests boundary, holds."""
    if side not in ("buy", "sell") or atr <= EPS or len(bars) < lookback + 2:
        return None
    box_bars = bars[-(lookback + 2):-2]
    break_bar = bars[-2]
    retest_bar = bars[-1]
    box_high = max(b.high for b in box_bars)
    box_low = min(b.low for b in box_bars)
    box_width = box_high - box_low
    if box_width <= EPS or box_width > box_max_atr * atr:
        return None
    tol = retest_tolerance_atr * atr
    if side == "buy":
        broke = break_bar.close > box_high
        retested = retest_bar.low <= box_high + tol and retest_bar.low >= box_high - tol
        held = retest_bar.close > box_high
        inv = float(box_low)
    else:
        broke = break_bar.close < box_low
        retested = retest_bar.high >= box_low - tol and retest_bar.high <= box_low + tol
        held = retest_bar.close < box_low
        inv = float(box_high)
    if not (broke and retested and held):
        return None
    if not _risk_within_cap(float(retest_bar.close), inv, atr, max_risk_atr):
        return None
    return TriggerHit(
        trigger_type="box_break_retest",
        mode="B_confirmed",
        side=side,
        bar_close_time=retest_bar.close_time,
        trigger_price=float(retest_bar.close),
        invalidation_price=inv,
        metrics=(("box_high", float(box_high)), ("box_low", float(box_low))),
        reasons=(
            Reason(
                "ENTRY_BOX_BREAK_RETEST",
                "ทะลุกรอบสะสมและกลับมาทดสอบแล้วยืนได้",
                "consolidation box broke, retested and held",
            ),
        ),
    )


def trigger_session_open(
    bars,
    side: str,
    sessions: tuple,
    tz,
    window_bars: int,
    spread_price: float | None,
    max_spread_atr: float,
    atr: float,
    max_risk_atr: float,
    invalidation_price: float,
    *,
    require_spread: bool = True,
) -> TriggerHit | None:
    """Mode B: directional close within first window_bars of a new session."""
    if side not in ("buy", "sell") or atr <= EPS or len(bars) < 2:
        return None
    if spread_price is None:
        if require_spread:
            return None
    elif (spread_price / atr) > max_spread_atr:
        return None
    last = bars[-1]
    curr_key = session_key(last.open_time, sessions, tz)
    if curr_key is None:
        return None
    bars_in_session = 0
    for bar in reversed(bars):
        key = session_key(bar.open_time, sessions, tz)
        if key == curr_key:
            bars_in_session += 1
        else:
            break
    if bars_in_session > window_bars:
        return None
    prev = bars[-2]
    aligned = last.close > prev.high if side == "buy" else last.close < prev.low
    if not aligned:
        return None
    if not _risk_within_cap(float(last.close), invalidation_price, atr, max_risk_atr):
        return None
    return TriggerHit(
        trigger_type="session_open",
        mode="B_confirmed",
        side=side,
        bar_close_time=last.close_time,
        trigger_price=float(last.close),
        invalidation_price=float(invalidation_price),
        metrics=(("bars_in_session", float(bars_in_session)), ("window_bars", float(window_bars))),
        reasons=(
            Reason(
                "ENTRY_SESSION_OPEN",
                f"เปิดรอบเซสชันและเบรกในทิศทางหลัก (แท่งที่ {bars_in_session})",
                f"session-open directional break (bar {bars_in_session})",
            ),
        ),
    )


def evaluate(
    ctx: MarketContext,
    *,
    mode: str,
    regime,
    value,
    structure,
    location,
    candle,
    cfg,
    indicators=None,
    structure_cfg=None,
    risk_cfg=None,
    candle_cfg=None,
    setup_id: str | None = None,
) -> EntryResult:
    """Evaluate Engine 06 triggers strictly on closed bars for one fixed mode."""
    if mode not in VALID_MODES:
        raise ValueError(f"unsupported entry mode: {mode!r}")

    atr_period = int(getattr(indicators, "atr_period", 14))
    max_risk_atr = float(getattr(cfg, "max_risk_atr", 1.5))
    momentum_threshold = float(getattr(cfg, "momentum_threshold", 0.35))
    ttl_bars = int(getattr(cfg, "setup_ttl_bars", 12))
    failed_cont_max_body = float(getattr(cfg, "failed_continuation_max_body_ratio", 0.30))
    box_lookback = int(getattr(cfg, "box_lookback_bars", 20))
    box_max_atr = float(getattr(cfg, "box_max_atr", 2.5))
    box_retest_tol = float(getattr(cfg, "box_retest_tolerance_atr", 0.25))
    session_window = int(getattr(cfg, "session_open_window_bars", 3))
    swing_strength = int(getattr(structure_cfg, "swing_strength", 2))
    body_threshold = float(getattr(candle_cfg, "body_ratio_threshold", 0.45))
    max_spread_atr = float(getattr(risk_cfg, "max_spread_atr", 0.15))

    view = select_view(ctx, ("entry", "setup", "context"))
    bars = usable_bars(view, ctx.decision_time)
    timeframe = view.timeframe if view is not None else ""
    snapshot = input_snapshot_id(
        ENGINE_ID,
        ctx.symbol,
        ctx.decision_time,
        bars,
        (mode, max_risk_atr, momentum_threshold, ttl_bars),
    )
    triggers_evaluated = MODE_A_PRIORITY if mode == "A_proactive" else MODE_B_PRIORITY

    def _result(
        status: str,
        valid: bool,
        reasons: list[Reason],
        candidate: EntryCandidate | None = None,
        fired: tuple[TriggerHit, ...] = (),
    ) -> EntryResult:
        return EntryResult(
            engine_id=ENGINE_ID,
            engine_version=ENGINE_VERSION,
            symbol=ctx.symbol,
            decision_time=ctx.decision_time,
            input_snapshot_id=snapshot,
            reasons=tuple(reasons),
            valid=valid,
            timeframe=timeframe,
            mode=mode,
            status=status,
            candidate=candidate,
            triggers_evaluated=triggers_evaluated,
            triggers_fired=fired,
        )

    if not bars:
        return _result("WAIT", False, [Reason("ENTRY_NO_BARS", "ไม่มีแท่งปิด", "no closed bars", "block")])
    if not getattr(regime, "valid", False) or getattr(regime, "regime", "") == "abnormal":
        return _result("NO_TRADE", False, [Reason("ENTRY_REGIME_BLOCKED", "สภาวะตลาดไม่เหมาะสม", "regime invalid/abnormal", "block")])
    if not getattr(location, "entry_eligible", False):
        return _result("NO_TRADE", True, [Reason("ENTRY_LOCATION_NOT_ELIGIBLE", "ราคายังไม่อยู่ในโซนเข้าที่ใช้งานได้", "location is not entry eligible", "info")])

    side = _side_from_direction(getattr(regime, "trend_direction", "none"))
    loc_side = _side_from_direction(getattr(location, "direction", "none"))
    struct_side = _side_from_direction(getattr(structure, "direction", "none"))
    if side == "none" or side != loc_side or side != struct_side:
        return _result(
            "WAIT",
            True,
            [Reason("ENTRY_DIRECTION_CONFLICT", "ทิศทางระหว่าง Regime/Structure/Location ไม่ตรงกัน", "direction conflict across engines", "warn")],
        )

    atrs = atr_series(bars, atr_period)
    atr = next((v for v in reversed(atrs) if v is not None), None)
    if atr is None or atr <= EPS:
        return _result("WAIT", False, [Reason("ENTRY_DATA_NOT_READY", "ATR ยังไม่พร้อม", "ATR not ready", "block")])

    entry_zones = tuple(getattr(location, "entry_zones", ()) or ())
    inv_zones = tuple(getattr(location, "invalidation_zones", ()) or ())
    last_close = float(bars[-1].close)
    active_entry_zone = next(
        (z for z in entry_zones if z.active and z.lower_price <= last_close <= z.upper_price),
        entry_zones[0] if entry_zones else None,
    )
    if active_entry_zone is None:
        return _result("NO_TRADE", True, [Reason("ENTRY_NO_ZONE", "ไม่พบโซนเข้า", "no active entry zone", "info")])

    if inv_zones:
        default_inv = float(inv_zones[0].lower_price if side == "buy" else inv_zones[0].upper_price)
    else:
        default_inv = float(active_entry_zone.lower_price if side == "buy" else active_entry_zone.upper_price)

    fired: list[TriggerHit] = []
    sessions = tuple(getattr(ctx.spec, "sessions", ()) or ())
    spread_current = getattr(getattr(ctx, "spread", None), "current", None)

    if mode == "A_proactive":
        for hit in (
            trigger_sweep_then_close_back(bars, side, structure, atr, max_risk_atr),
            trigger_micro_shift(bars, side, swing_strength, atr, max_risk_atr),
            trigger_failed_continuation(
                bars, side, float(getattr(candle, "body_ratio", 1.0)), failed_cont_max_body, atr, max_risk_atr
            ),
            trigger_tight_invalidation(bars, side, default_inv, atr, max_risk_atr),
        ):
            if hit is not None:
                fired.append(hit)
    else:
        # Mode B requires directional value state alignment
        val_state = getattr(value, "state", "unknown")
        val_ok = (side == "buy" and val_state in ("accepted_above", "balanced")) or (
            side == "sell" and val_state in ("accepted_below", "balanced")
        )
        if not val_ok:
            return _result(
                "WAIT",
                True,
                [Reason("ENTRY_VALUE_NOT_ALIGNED", f"สถานะมูลค่า ({val_state}) ยังไม่สอดคล้อง", f"value state ({val_state}) not aligned", "info")],
            )
        for hit in (
            trigger_box_break_retest(bars, side, box_lookback, box_max_atr, box_retest_tol, atr, max_risk_atr),
            trigger_micro_break(bars, side, swing_strength, default_inv, atr, max_risk_atr),
            trigger_momentum_confirm(bars, side, candle, momentum_threshold, default_inv, atr, max_risk_atr),
            trigger_first_directional(bars, side, candle, body_threshold, default_inv, atr, max_risk_atr),
            trigger_session_open(
                bars,
                side,
                sessions,
                ctx.timezone,
                session_window,
                spread_current,
                max_spread_atr,
                atr,
                max_risk_atr,
                default_inv,
                require_spread=(ctx.mode != "backtest"),
            ),
        ):
            if hit is not None:
                fired.append(hit)

    if not fired:
        return _result("WAIT", True, [Reason("ENTRY_NO_TRIGGER", "ยังไม่พบ Trigger ที่เข้าเงื่อนไข", "no entry trigger fired", "info")])

    priority = MODE_A_PRIORITY if mode == "A_proactive" else MODE_B_PRIORITY
    fired_sorted = sorted(fired, key=lambda h: priority.index(h.trigger_type))
    chosen = fired_sorted[0]
    sid = setup_id or _make_id("SET", ctx.symbol, mode, side, active_entry_zone.zone_id, chosen.bar_close_time.isoformat())
    cid = _make_id("CND", sid, chosen.trigger_type, chosen.bar_close_time.isoformat())
    confidence = round(min(1.0, len(fired_sorted) / 3.0), 4)
    candidate = EntryCandidate(
        candidate_id=cid,
        setup_id=sid,
        mode=mode,
        side=side,
        setup_family=chosen.trigger_type,
        trigger_type=chosen.trigger_type,
        trigger_time=chosen.bar_close_time,
        confirmation_time=ctx.decision_time,
        entry_price=chosen.trigger_price,
        invalidation_price=chosen.invalidation_price,
        location_zone_id=active_entry_zone.zone_id,
        confidence=confidence,
        expires_at_bar_index=len(bars) - 1 + ttl_bars,
        evidence=chosen.reasons,
    )
    return _result("TRIGGERED", True, list(chosen.reasons), candidate=candidate, fired=tuple(fired_sorted))
