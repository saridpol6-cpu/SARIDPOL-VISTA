"""Engine 04 — Location Intelligence.

Fibonacci retracement and extension zones, adaptive pullback zone, structure
zone and zone invalidation. Anchors come only from the parent impulse leg that
Engine 03 identified (docs/formula-specification.md section 9).

Audit F-02: zones are split into entry candidates, target projections and
invalidation/risk zones. An invalidation zone can never make ``price_in_zone``
or ``entry_eligible`` true.

Audit F-04: a swing pair is never inferred from bar-index order. The leg must
carry both swing ids, the right direction, a confirmation time that is already
known, and it must not be stale.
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
ENGINE_VERSION = "1.1.0"

PULLBACK_LOW = 0.382
PULLBACK_HIGH = 0.618

ENTRY_ZONE_TYPES = ("retracement", "pullback")
TARGET_ZONE_TYPES = ("extension",)
INVALIDATION_ZONE_TYPES = ("invalidation",)
REFERENCE_ZONE_TYPES = ("structure",)

ZONE_ROLES = {
    "entry_candidate": ENTRY_ZONE_TYPES,
    "target_projection": TARGET_ZONE_TYPES,
    "invalidation_risk": INVALIDATION_ZONE_TYPES,
    "reference": REFERENCE_ZONE_TYPES,
}

ROLE_BY_TYPE = {
    zone_type: role for role, zone_types in ZONE_ROLES.items() for zone_type in zone_types
}


def fib_retracement(start: float, end: float, ratio: float) -> float:
    """Retracement of a leg from ``start`` to ``end`` (signed range)."""

    return end - ratio * (end - start)


def fib_extension(start: float, end: float, ratio: float) -> float:
    """Extension beyond ``end`` by ``(ratio - 1)`` times the leg range."""

    return end + (ratio - 1.0) * (end - start)


def zone_contains(zone: Zone, price: float) -> bool:
    return zone.lower_price <= price <= zone.upper_price


def price_in_types(zones: tuple[Zone, ...], price: float, types: tuple[str, ...]) -> bool:
    """True when an active zone of one of ``types`` holds ``price``.

    The zone type whitelist is explicit, so an invalidation zone is never
    counted as an entry zone by accident (audit F-02).
    """

    return any(
        zone.active and zone.zone_type in types and zone_contains(zone, price)
        for zone in zones
    )


def price_in_role(zones: tuple[Zone, ...], price: float, role: str) -> bool:
    return any(
        zone.active and zone.role == role and zone_contains(zone, price) for zone in zones
    )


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
        role=ROLE_BY_TYPE[zone_type],
    )


def _leg_by_swing_id(swings, swing_id: str):
    return next((swing for swing in swings if swing.swing_id == swing_id), None)


def _leg_problem(leg, structure, ctx, bars, max_age: int) -> tuple[str, str, str] | None:
    """Validate the parent leg. Returns ``(code, text_th, text_en)`` or None."""

    swings = tuple(getattr(structure, "swings", ()))
    if leg.direction not in ("up", "down"):
        return (
            "LOCATION_LEG_DIRECTION_INVALID",
            f"ขาแม่มีทิศทางไม่ถูกต้อง ({leg.direction})",
            f"the parent leg has an invalid direction ({leg.direction})",
        )
    if leg.direction == "up" and not leg.end_price > leg.start_price:
        return (
            "LOCATION_LEG_PRICE_ORDER_INVALID",
            "ราคาปลายขาไม่สูงกว่าราคาเริ่มขา ทั้งที่ระบุเป็นขาขึ้น",
            "the end price is not above the start price for an up leg",
        )
    if leg.direction == "down" and not leg.end_price < leg.start_price:
        return (
            "LOCATION_LEG_PRICE_ORDER_INVALID",
            "ราคาปลายขาไม่ต่ำกว่าราคาเริ่มขา ทั้งที่ระบุเป็นขาลง",
            "the end price is not below the start price for a down leg",
        )

    start = _leg_by_swing_id(swings, leg.start_swing_id)
    end = _leg_by_swing_id(swings, leg.end_swing_id)
    if start is None or end is None:
        return (
            "LOCATION_LEG_SWING_UNKNOWN",
            "ไม่พบ swing ที่อ้างถึงในโครงสร้างปัจจุบัน",
            "a swing the leg refers to is not in the current structure",
        )
    if abs(start.price - leg.start_price) > 1e-9 or abs(end.price - leg.end_price) > 1e-9:
        return (
            "LOCATION_LEG_SWING_MISMATCH",
            "ราคาในขาแม่ไม่ตรงกับราคาของ swing ที่อ้างถึง",
            "the leg prices do not match the prices of the referenced swings",
        )
    if start.kind != ("low" if leg.direction == "up" else "high") or end.kind != (
        "high" if leg.direction == "up" else "low"
    ):
        return (
            "LOCATION_LEG_SWING_KIND_INVALID",
            "ชนิดของ swing ไม่ตรงกับทิศทางของขาแม่",
            "the swing kinds do not match the leg direction",
        )
    if leg.confirmation_time > ctx.decision_time:
        return (
            "LOCATION_LEG_NOT_CONFIRMED",
            "ขาแม่ยังไม่ถูกยืนยัน ณ เวลาตัดสินใจ",
            "the parent leg is not confirmed at the decision time",
        )
    if leg.end_bar_index >= len(bars) or bars[leg.end_bar_index].close_time > ctx.decision_time:
        return (
            "LOCATION_LEG_FUTURE_BARS",
            "ขาแม้อ้างถึงแท่งที่ยังไม่ปิด ณ เวลาตัดสินใจ",
            "the parent leg refers to bars that are not closed at the decision time",
        )
    age = (len(bars) - 1) - leg.end_bar_index
    if age > max_age:
        return (
            "LOCATION_LEG_STALE",
            f"ขาแม่เก่าเกินไป ({age} แท่ง เกินเพดาน {max_age})",
            f"the parent leg is stale ({age} bars, limit {max_age})",
        )
    return None


def evaluate(ctx: MarketContext, structure, cfg, indicators=None) -> LocationResult:
    atr_period = int(getattr(indicators, "atr_period", 14))
    levels = tuple(getattr(cfg, "retracement_levels", (0.382, 0.5, 0.618, 0.786)))
    extensions = tuple(getattr(cfg, "extension_levels", (1.272, 1.618)))
    width_atr = float(getattr(cfg, "zone_width_atr", 0.25))
    width_max_atr = float(getattr(cfg, "zone_width_max_atr", 0.75))
    require_confirmed = bool(getattr(cfg, "require_confirmed_structure", True))
    max_leg_age = int(getattr(cfg, "max_leg_age_bars", 200))

    view = select_view(ctx, ("setup", "entry", "context", "structure"))
    bars = usable_bars(view, ctx.decision_time)
    snapshot = input_snapshot_id(
        ENGINE_ID,
        ctx.symbol,
        ctx.decision_time,
        bars,
        (structure.input_snapshot_id, levels, extensions, width_atr, width_max_atr, max_leg_age),
    )
    timeframe = view.timeframe if view is not None else ""
    atrs = atr_series(bars, atr_period)
    atr = next((value for value in reversed(atrs) if value is not None), None)

    def invalid(code: str, text_th: str, text_en: str) -> LocationResult:
        return LocationResult(
            engine_id=ENGINE_ID,
            engine_version=ENGINE_VERSION,
            symbol=ctx.symbol,
            decision_time=ctx.decision_time,
            input_snapshot_id=snapshot,
            reasons=(Reason(code, text_th, text_en, "block"),),
            valid=False,
            timeframe=timeframe,
            direction="none",
            zones=(),
            price_in_zone=False,
            nearest_zone_id=None,
            invalidation_rule="no validated parent leg",
            source_structure_id=None,
        )

    if not bars or atr is None or atr <= 0:
        return invalid(
            "LOCATION_INSUFFICIENT_BARS",
            "ข้อมูลไม่พอสำหรับคำนวณโซนราคา",
            "not enough closed bars to build price zones",
        )

    structure_state = getattr(structure, "state", "UNCONFIRMED")
    confirmed_states = ("CLOSE_CONFIRMED", "STRUCTURE_CONFIRMED", "LOCATION_READY")
    structure_ok = structure_state in confirmed_states or not require_confirmed
    if require_confirmed and not structure_ok:
        return invalid(
            "LOCATION_STRUCTURE_UNCONFIRMED",
            f"โครงสร้างยังไม่ยืนยัน (สถานะ {structure_state}) จึงยังไม่สร้างโซนที่ใช้งานได้",
            f"structure is not confirmed (state {structure_state}), so no zone is active",
        )

    leg = getattr(structure, "parent_leg", None)
    if leg is None:
        return invalid(
            "LOCATION_NO_PARENT_LEG",
            "ยังไม่มีขาแม่ที่ยืนยันแล้ว จึงยังไม่มีจุดยึด Fibonacci",
            "no confirmed parent impulse leg, so there is no Fibonacci anchor",
        )

    problem = _leg_problem(leg, structure, ctx, bars, max_leg_age)
    if problem is not None:
        return invalid(*problem)

    direction = leg.direction
    start, end = float(leg.start_price), float(leg.end_price)
    anchor_ids = f"{leg.start_swing_id}-{leg.end_swing_id}"
    leg_end_index = leg.end_bar_index

    leg_invalidated = not leg.valid
    invalidated_at = leg.invalidated_at
    for offset in range(leg_end_index + 1, len(bars)):
        bar = bars[offset]
        if direction == "up" and bar.close < start:
            leg_invalidated = True
            invalidated_at = invalidated_at or bar.close_time
            break
        if direction == "down" and bar.close > start:
            leg_invalidated = True
            invalidated_at = invalidated_at or bar.close_time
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

    source_id = leg.leg_id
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

    end_swing = _leg_by_swing_id(tuple(getattr(structure, "swings", ())), leg.end_swing_id)
    if end_swing is not None:
        zones.append(
            _zone(
                "structure",
                None,
                end_swing.price - width,
                end_swing.price + width,
                source_id,
                ctx.decision_time,
                invalidation,
                active,
                len(levels) + len(extensions) + 2,
            )
        )

    zone_tuple = tuple(zones)
    entry_zones = tuple(zone for zone in zone_tuple if zone.role == "entry_candidate")
    target_zones = tuple(zone for zone in zone_tuple if zone.role == "target_projection")
    invalidation_zones = tuple(zone for zone in zone_tuple if zone.role == "invalidation_risk")

    price = float(bars[-1].close)
    tradable_types = ENTRY_ZONE_TYPES + TARGET_ZONE_TYPES
    price_in_zone = active and price_in_types(zone_tuple, price, tradable_types)
    price_in_entry_zone = active and price_in_types(zone_tuple, price, ENTRY_ZONE_TYPES)
    price_in_invalidation_zone = active and price_in_types(
        zone_tuple, price, INVALIDATION_ZONE_TYPES
    )
    entry_eligible = bool(
        active
        and structure_ok
        and leg.valid
        and price_in_entry_zone
        and not price_in_invalidation_zone
    )

    nearest_zone_id = None
    if active:
        candidates = [
            zone
            for zone in zone_tuple
            if zone.zone_type in ENTRY_ZONE_TYPES + TARGET_ZONE_TYPES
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
                f"ราคาปิดเลยจุดเริ่มขา ({start:.4f}) ขาแม่ถูกยกเลิก ทุกโซนใช้งานไม่ได้",
                f"a close crossed the leg origin ({start:.4f}); the parent leg is invalid and "
                f"every zone is inactive",
                "warn",
            )
        )
        if invalidated_at is not None:
            reasons.append(
                Reason(
                    "LOCATION_INVALIDATED_AT",
                    f"ขาแม่ถูกยกเลิกเมื่อ {invalidated_at.isoformat()}",
                    f"the parent leg was invalidated at {invalidated_at.isoformat()}",
                )
            )
    else:
        reasons.append(
            Reason(
                "LOCATION_ZONE_ACTIVE",
                f"มีโซนใช้งาน {len(zone_tuple)} โซนจากขา {direction}",
                f"{len(zone_tuple)} zones are active from the {direction} leg",
            )
        )
        reasons.append(
            Reason(
                f"LOCATION_{direction.upper()}_LEG",
                f"ใช้ swing {anchor_ids} เป็นจุดยึด Fibonacci",
                f"swings {anchor_ids} anchor the Fibonacci levels",
            )
        )
        if price_in_entry_zone:
            reasons.append(
                Reason(
                    "LOCATION_PRICE_IN_ENTRY_ZONE",
                    "ราคาปัจจุบันอยู่ในโซนเข้า (entry candidate)",
                    "the current price is inside an entry candidate zone",
                )
            )
        if price_in_invalidation_zone:
            reasons.append(
                Reason(
                    "LOCATION_PRICE_IN_INVALIDATION_ZONE",
                    "ราคาปัจจุบันอยู่ในโซนยกเลิก ใช้เพื่อวิเคราะห์ความเสี่ยงเท่านั้น",
                    "the current price is inside an invalidation zone; risk analysis only",
                    "warn",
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
        zones=zone_tuple,
        price_in_zone=price_in_zone,
        nearest_zone_id=nearest_zone_id,
        invalidation_rule=invalidation,
        source_structure_id=source_id,
        entry_zones=entry_zones,
        target_zones=target_zones,
        invalidation_zones=invalidation_zones,
        price_in_entry_zone=price_in_entry_zone,
        price_in_invalidation_zone=price_in_invalidation_zone,
        entry_eligible=entry_eligible,
    )
