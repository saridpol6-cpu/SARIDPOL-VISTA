"""Engine 04 — Location Intelligence.

Fibonacci retracement and extension zones, adaptive pullback zone,
structure-based location and zone invalidation. Anchors come only from
confirmed swings (docs/formula-specification.md section 9).
"""

from __future__ import annotations

from ..indicators.series import atr_series, mean_of
from ..models import (
    LocationResult,
    MarketContext,
    Reason,
    Zone,
    input_snapshot_id,
    select_view,
    usable_bars,
)

ENGINE_ID = "E04"
ENGINE_VERSION = "1.0.0"

PULLBACK_LOW = 0.382
PULLBACK_HIGH = 0.618


def fib_retracement(start: float, end: float, ratio: float) -> float:
    """Retracement of a leg from ``start`` to ``end`` (signed range)."""

    return end - ratio * (end - start)


def fib_extension(start: float, end: float, ratio: float) -> float:
    """Extension beyond ``end`` by ``(ratio - 1)`` times the leg range."""

    return end + (ratio - 1.0) * (end - start)


def _zone(
    zone_type: str,
    ratio: float | None,
    lower: float,
    upper: float,
    source_id: str,
    created,
    invalidation: str,
    active: bool,
    index: int,
) -> Zone:
    return Zone(
        zone_id=f"Z-{source_id}-{zone_type}-{index:02d}",
        zone_type=zone_type,
        ratio=ratio,
        upper_price=round(upper, 6),
        lower_price=round(lower, 6),
        source_structure_id=source_id,
        creation_timestamp=created,
        invalidation_condition=invalidation,
        active=active,
    )


def evaluate(ctx: MarketContext, structure, cfg, indicators=None) -> LocationResult:
    atr_period = int(getattr(indicators, "atr_period", 14))
    levels = tuple(getattr(cfg, "retracement_levels", (0.382, 0.5, 0.618, 0.786)))
    extensions = tuple(getattr(cfg, "extension_levels", (1.272, 1.618)))
    width_atr = float(getattr(cfg, "zone_width_atr", 0.25))
    width_max_atr = float(getattr(cfg, "zone_width_max_atr", 0.75))
    require_confirmed = bool(getattr(cfg, "require_confirmed_structure", True))

    view = select_view(ctx, ("setup", "entry", "context", "structure"))
    bars = usable_bars(view, ctx.decision_time)
    snapshot = input_snapshot_id(
        ENGINE_ID,
        ctx.symbol,
        ctx.decision_time,
        bars,
        (structure.input_snapshot_id, levels, extensions, width_atr, width_max_atr),
    )
    timeframe = view.timeframe if view is not None else ""
    atrs = atr_series(bars, atr_period)
    atr = next((value for value in reversed(atrs) if value is not None), None)

    def invalid(code: str, text_th: str, text_en: str, severity: str = "block") -> LocationResult:
        return LocationResult(
            engine_id=ENGINE_ID,
            engine_version=ENGINE_VERSION,
            symbol=ctx.symbol,
            decision_time=ctx.decision_time,
            input_snapshot_id=snapshot,
            reasons=(Reason(code, text_th, text_en, severity),),
            valid=False,
            timeframe=timeframe,
            direction="none",
            zones=(),
            price_in_zone=False,
            nearest_zone_id=None,
            invalidation_rule="no confirmed structure",
            source_structure_id=None,
        )

    if not bars or atr is None or atr <= 0:
        return invalid(
            "LOCATION_INSUFFICIENT_BARS",
            "ข้อมูลไม่พอสำหรับคำนวณโซนราคา",
            "not enough closed bars to build price zones",
        )

    swings = tuple(
        swing
        for swing in getattr(structure, "swings", ())
        if swing.confirmation_time <= ctx.decision_time
    )
    high = next((swing for swing in reversed(swings) if swing.kind == "high"), None)
    low = next((swing for swing in reversed(swings) if swing.kind == "low"), None)
    if high is None or low is None:
        return invalid(
            "LOCATION_NO_STRUCTURE",
            "ยังไม่มี swing ที่ยืนยันแล้วทั้งสองด้าน",
            "no confirmed swing high and swing low pair exists yet",
        )

    if high.bar_index > low.bar_index:
        direction = "up"
        start, end = low.price, high.price
        anchor_ids = f"{low.swing_id}-{high.swing_id}"
    else:
        direction = "down"
        start, end = high.price, low.price
        anchor_ids = f"{high.swing_id}-{low.swing_id}"

    structure_state = getattr(structure, "state", "UNCONFIRMED")
    confirmed_states = ("CLOSE_CONFIRMED", "STRUCTURE_CONFIRMED", "LOCATION_READY")
    structure_ok = structure_state in confirmed_states or not require_confirmed
    if require_confirmed and not structure_ok:
        return invalid(
            "LOCATION_STRUCTURE_UNCONFIRMED",
            f"โครงสร้างยังไม่ยืนยัน (สถานะ {structure_state}) จึงยังไม่สร้างโซนที่ใช้งานได้",
            f"structure is not confirmed (state {structure_state}), so no zone is active",
        )

    leg_end_index = max(high.bar_index, low.bar_index)
    leg_invalidated = False
    for bar in bars[leg_end_index + 1:]:
        if direction == "up" and bar.close < start:
            leg_invalidated = True
            break
        if direction == "down" and bar.close > start:
            leg_invalidated = True
            break

    atr_mean = mean_of([value for value in atrs if value is not None], 50)
    volatility_factor = max(0.0, (atr / atr_mean) - 1.0) if atr_mean else 0.0
    width = min(width_atr * atr * (1.0 + volatility_factor), width_max_atr * atr)
    if width <= 0:
        width = width_atr * atr

    if direction == "up":
        invalidation = f"a close below {start:.4f} invalidates the bullish leg"
    else:
        invalidation = f"a close above {start:.4f} invalidates the bearish leg"

    source_id = f"LEG-{anchor_ids}"
    zones: list[Zone] = []
    active = not leg_invalidated

    for index, ratio in enumerate(levels):
        center = fib_retracement(start, end, ratio)
        zones.append(
            _zone(
                "retracement",
                ratio,
                center - width,
                center + width,
                source_id,
                ctx.decision_time,
                invalidation,
                active,
                index,
            )
        )
    for index, ratio in enumerate(extensions):
        center = fib_extension(start, end, ratio)
        zones.append(
            _zone(
                "extension",
                ratio,
                center - width,
                center + width,
                source_id,
                ctx.decision_time,
                invalidation,
                active,
                index,
            )
        )

    pullback_low = min(
        fib_retracement(start, end, PULLBACK_LOW), fib_retracement(start, end, PULLBACK_HIGH)
    )
    pullback_high = max(
        fib_retracement(start, end, PULLBACK_LOW), fib_retracement(start, end, PULLBACK_HIGH)
    )
    zones.append(
        _zone(
            "pullback",
            None,
            pullback_low,
            pullback_high,
            source_id,
            ctx.decision_time,
            invalidation,
            active,
            len(levels) + len(extensions),
        )
    )
    zones.append(
        _zone(
            "invalidation",
            None,
            start - width,
            start + width,
            source_id,
            ctx.decision_time,
            invalidation,
            active,
            len(levels) + len(extensions) + 1,
        )
    )

    last_swing = max(swings, key=lambda swing: swing.bar_index)
    zone_index = len(levels) + len(extensions) + 2
    zones.append(
        _zone(
            "structure",
            None,
            last_swing.price - width,
            last_swing.price + width,
            source_id,
            ctx.decision_time,
            invalidation,
            active,
            zone_index,
        )
    )

    price = float(bars[-1].close)
    price_in_zone = active and any(
        zone.active and zone.lower_price <= price <= zone.upper_price for zone in zones
    )
    nearest_zone_id = None
    if active:
        candidates = [
            zone
            for zone in zones
            if zone.zone_type in ("retracement", "pullback", "structure", "extension")
        ]
        if candidates:
            nearest = min(
                candidates,
                key=lambda zone: abs(price - ((zone.lower_price + zone.upper_price) / 2.0)),
            )
            nearest_zone_id = nearest.zone_id

    reasons: list[Reason] = []
    if leg_invalidated:
        reasons.append(
            Reason(
                "LOCATION_ZONE_INVALIDATED",
                f"ราคาปิดเลยจุดเริ่มขา ({start:.4f}) โซนทั้งหมดถูกยกเลิก",
                f"a close crossed the leg origin ({start:.4f}); every zone is inactive",
                "warn",
            )
        )
    else:
        reasons.append(
            Reason(
                "LOCATION_ZONE_ACTIVE",
                f"มีโซนใช้งาน {len(zones)} โซนจากขา {direction}",
                f"{len(zones)} zones are active from the {direction} leg",
            )
        )
        reasons.append(
            Reason(
                f"LOCATION_{direction.upper()}_LEG",
                f"ใช้ swing {anchor_ids} เป็นจุดยึด Fibonacci",
                f"swings {anchor_ids} anchor the Fibonacci levels",
            )
        )
        if price_in_zone:
            reasons.append(
                Reason(
                    "LOCATION_PRICE_IN_ZONE",
                    "ราคาปัจจุบันอยู่ในโซนที่ใช้งาน",
                    "the current price is inside an active zone",
                )
            )

    return LocationResult(
        engine_id=ENGINE_ID,
        engine_version=ENGINE_VERSION,
        symbol=ctx.symbol,
        decision_time=ctx.decision_time,
        input_snapshot_id=snapshot,
        reasons=tuple(reasons),
        valid=True,
        timeframe=timeframe,
        direction=direction,
        zones=tuple(zones),
        price_in_zone=price_in_zone,
        nearest_zone_id=nearest_zone_id,
        invalidation_rule=invalidation,
        source_structure_id=source_id,
    )
