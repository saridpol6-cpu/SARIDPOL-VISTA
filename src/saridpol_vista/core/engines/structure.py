"""Engine 03 — Structural Intelligence.

Swing detection, HH/HL/LH/LL labels, break of structure, change of character,
liquidity sweep, failed breakout, parent structure and the structure state
machine (docs/state-machines.md section 2).

Look-ahead rule: a swing exists only from the close of bar ``i + strength``.
Every event carries ``confirmation_time``.
"""

from __future__ import annotations

from ..indicators.series import atr_series
from ..models import (
    MarketContext,
    Reason,
    StructureEvent,
    StructureResult,
    SwingPoint,
    input_snapshot_id,
    select_view,
    usable_bars,
)

ENGINE_ID = "E03"
ENGINE_VERSION = "1.0.0"

EVENT_KINDS = ("BOS", "CHOCH", "SWEEP", "FAILED_BREAK", "WICK_BREAK", "INVALIDATION")


def _is_swing_high(bars, index: int, strength: int) -> bool:
    high = bars[index].high
    if not (high > bars[index - 1].high and high > bars[index + 1].high):
        return False
    for offset in range(2, strength + 1):
        if high < bars[index - offset].high or high < bars[index + offset].high:
            return False
    return True


def _is_swing_low(bars, index: int, strength: int) -> bool:
    low = bars[index].low
    if not (low < bars[index - 1].low and low < bars[index + 1].low):
        return False
    for offset in range(2, strength + 1):
        if low > bars[index - offset].low or low > bars[index + offset].low:
            return False
    return True


def detect_swings(bars, strength: int = 2) -> tuple[SwingPoint, ...]:
    """Return swings with the time each one becomes known."""

    swings: list[SwingPoint] = []
    for index in range(strength, len(bars) - strength):
        if _is_swing_high(bars, index, strength):
            kind = "high"
        elif _is_swing_low(bars, index, strength):
            kind = "low"
        else:
            continue
        swings.append(
            SwingPoint(
                swing_id=f"SW-{index:04d}-{'H' if kind == 'high' else 'L'}",
                kind=kind,
                price=bars[index].high if kind == "high" else bars[index].low,
                bar_index=index,
                event_time=bars[index].close_time,
                confirmation_time=bars[index + strength].close_time,
                strength=strength,
            )
        )
    return tuple(swings)


def label_swings(swings: tuple[SwingPoint, ...]) -> tuple[SwingPoint, ...]:
    """Add HH/HL/LH/LL labels by comparing consecutive swings of one kind."""

    labeled: list[SwingPoint] = []
    previous: dict[str, SwingPoint] = {}
    for swing in swings:
        label = ""
        reference = previous.get(swing.kind)
        if reference is not None:
            if swing.kind == "high":
                label = "HH" if swing.price > reference.price else "LH"
            else:
                label = "HL" if swing.price > reference.price else "LL"
        previous[swing.kind] = swing
        labeled.append(
            SwingPoint(
                swing_id=swing.swing_id,
                kind=swing.kind,
                price=swing.price,
                bar_index=swing.bar_index,
                event_time=swing.event_time,
                confirmation_time=swing.confirmation_time,
                strength=swing.strength,
                label=label,
            )
        )
    return tuple(labeled)


def structure_direction(high: SwingPoint | None, low: SwingPoint | None) -> str:
    if high is None or low is None:
        return "none"
    if high.label == "HH" and low.label == "HL":
        return "up"
    if high.label == "LH" and low.label == "LL":
        return "down"
    return "none"


def evaluate(ctx: MarketContext, cfg, indicators=None) -> StructureResult:
    atr_period = int(getattr(indicators, "atr_period", 14))
    strength = int(getattr(cfg, "swing_strength", 2))
    confirm_bars = int(getattr(cfg, "confirm_bars", 2))
    max_backtrack = int(getattr(cfg, "max_backtrack_bars", 200))
    min_swing_atr = float(getattr(cfg, "min_swing_atr", 0.5))
    sweep_lookback = int(getattr(cfg, "sweep_lookback", 10))

    view = select_view(ctx, ("setup", "entry", "context", "structure"))
    bars = usable_bars(view, ctx.decision_time)
    snapshot = input_snapshot_id(
        ENGINE_ID,
        ctx.symbol,
        ctx.decision_time,
        bars,
        (strength, confirm_bars, min_swing_atr, sweep_lookback),
    )
    timeframe = view.timeframe if view is not None else ""
    atr_values = atr_series(bars, atr_period)
    atr = atr_values[-1] if atr_values else None

    def result(**fields) -> StructureResult:
        base = dict(
            engine_id=ENGINE_ID,
            engine_version=ENGINE_VERSION,
            symbol=ctx.symbol,
            decision_time=ctx.decision_time,
            input_snapshot_id=snapshot,
            reasons=(),
            valid=True,
            timeframe=timeframe,
            state="UNCONFIRMED",
            direction="none",
            swings=(),
            events=(),
            active_structures=(),
            parent_structure_id=None,
            invalidation_rule="no confirmed structure",
            atr=atr,
        )
        base.update(fields)
        return StructureResult(**base)

    needed = 2 * strength + 3
    if len(bars) < needed:
        return result(
            valid=False,
            reasons=(
                Reason(
                    "STRUCTURE_INSUFFICIENT_BARS",
                    f"ข้อมูลไม่พอ: ต้องมีอย่างน้อย {needed} แท่งปิด",
                    f"need at least {needed} closed bars",
                    "block",
                ),
            ),
        )

    swings = label_swings(detect_swings(bars, strength))

    # Noise filter: ignore a swing closer than min_swing_atr * ATR to the
    # previous swing that survived the filter.
    if atr is not None and atr > 0 and min_swing_atr > 0:
        filtered: list[SwingPoint] = []
        for swing in swings:
            if filtered and abs(swing.price - filtered[-1].price) < min_swing_atr * atr:
                continue
            filtered.append(swing)
        swings = label_swings(tuple(filtered))

    reasons: list[Reason] = []
    events: list[StructureEvent] = []
    confirmed_high: SwingPoint | None = None
    confirmed_low: SwingPoint | None = None
    pending: dict | None = None
    last_wick_index: dict[tuple[str, float], int] = {}
    broken_levels: set[tuple[str, float]] = set()
    invalidated = False
    swing_pointer = 0

    for index, bar in enumerate(bars):
        while (
            swing_pointer < len(swings)
            and swings[swing_pointer].bar_index + strength <= index
        ):
            swing = swings[swing_pointer]
            if swing.kind == "high":
                if confirmed_high is None or swing.price != confirmed_high.price:
                    pending = None
                confirmed_high = swing
            else:
                if confirmed_low is None or swing.price != confirmed_low.price:
                    pending = None
                confirmed_low = swing
            swing_pointer += 1

        trend = structure_direction(confirmed_high, confirmed_low)

        if trend == "up" and confirmed_low is not None and bar.close < confirmed_low.price:
            events.append(
                StructureEvent(
                    event_id=f"EV-{index:04d}-INVALIDATION",
                    kind="INVALIDATION",
                    level=confirmed_low.price,
                    close_confirmed=True,
                    event_time=bar.close_time,
                    confirmation_time=bar.close_time,
                    direction="down",
                )
            )
            invalidated = True
            break
        if trend == "down" and confirmed_high is not None and bar.close > confirmed_high.price:
            events.append(
                StructureEvent(
                    event_id=f"EV-{index:04d}-INVALIDATION",
                    kind="INVALIDATION",
                    level=confirmed_high.price,
                    close_confirmed=True,
                    event_time=bar.close_time,
                    confirmation_time=bar.close_time,
                    direction="up",
                )
            )
            invalidated = True
            break

        if pending is not None:
            side = pending["side"]
            level = pending["level"]
            beyond = bar.close > level if side == "high" else bar.close < level
            if beyond:
                pending["count"] += 1
                if pending["count"] >= confirm_bars:
                    expected = "up" if side == "high" else "down"
                    kind = "CHOCH" if trend not in ("none", expected) else "BOS"
                    events.append(
                        StructureEvent(
                            event_id=f"EV-{index:04d}-{kind}",
                            kind=kind,
                            level=level,
                            close_confirmed=True,
                            event_time=bar.close_time,
                            confirmation_time=bar.close_time,
                            direction="up" if side == "high" else "down",
                        )
                    )
                    broken_levels.add((side, level))
                    pending = None
                    reasons.append(
                        Reason(
                            f"STRUCTURE_{kind}",
                            f"ปิดยืนยันทะลุระดับ {level:.4f} ({kind})",
                            f"a closed bar confirmed the break of {level:.4f} ({kind})",
                        )
                    )
            else:
                events.append(
                    StructureEvent(
                        event_id=f"EV-{index:04d}-FAILED_BREAK",
                        kind="FAILED_BREAK",
                        level=level,
                        close_confirmed=False,
                        event_time=bar.close_time,
                        confirmation_time=bar.close_time,
                        direction="up" if side == "high" else "down",
                    )
                )
                reasons.append(
                    Reason(
                        "STRUCTURE_FAILED_BREAK",
                        f"ทะลุระดับ {level:.4f} แล้วกลับเข้ามาไม่ได้",
                        f"price closed back inside after breaking {level:.4f}",
                        "warn",
                    )
                )
                pending = None
            continue

        for side, level_swing in (("high", confirmed_high), ("low", confirmed_low)):
            if level_swing is None:
                continue
            level = level_swing.price
            if (side, level) in broken_levels:
                continue

            if side == "high":
                wicked = bar.high > level and bar.close <= level
            else:
                wicked = bar.low < level and bar.close >= level

            if wicked:
                last_index = last_wick_index.get((side, level))
                if last_index is not None and index - last_index < sweep_lookback:
                    continue
                last_wick_index[(side, level)] = index
                midpoint = (bar.high + bar.low) / 2.0
                rejected = bar.close < midpoint if side == "high" else bar.close > midpoint
                kind = "SWEEP" if rejected else "WICK_BREAK"
                events.append(
                    StructureEvent(
                        event_id=f"EV-{index:04d}-{kind}",
                        kind=kind,
                        level=level,
                        close_confirmed=False,
                        event_time=bar.close_time,
                        confirmation_time=bar.close_time,
                        direction="up" if side == "high" else "down",
                    )
                )
                reasons.append(
                    Reason(
                        f"STRUCTURE_{kind}",
                        (
                            f"ไส้แท่งทะลุ {level:.4f} แต่ราคาปิดกลับเข้ามา ({kind})"
                        ),
                        f"the wick broke {level:.4f} but the close came back inside ({kind})",
                        "warn",
                    )
                )
                continue

            broke = bar.close > level if side == "high" else bar.close < level
            if broke:
                if confirm_bars <= 1:
                    expected = "up" if side == "high" else "down"
                    kind = "CHOCH" if trend not in ("none", expected) else "BOS"
                    events.append(
                        StructureEvent(
                            event_id=f"EV-{index:04d}-{kind}",
                            kind=kind,
                            level=level,
                            close_confirmed=True,
                            event_time=bar.close_time,
                            confirmation_time=bar.close_time,
                            direction="up" if side == "high" else "down",
                        )
                    )
                    broken_levels.add((side, level))
                    reasons.append(
                        Reason(
                            f"STRUCTURE_{kind}",
                            f"ปิดยืนยันทะลุระดับ {level:.4f} ({kind})",
                            f"a closed bar confirmed the break of {level:.4f} ({kind})",
                        )
                    )
                else:
                    pending = {
                        "side": side,
                        "level": level,
                        "count": 1,
                        "start_index": index,
                    }

    active = tuple(
        event
        for event in events[-max(1, max_backtrack):]
        if event.invalidated_at is None and event.kind != "INVALIDATION"
    )
    if active:
        reasons.append(
            Reason(
                "STRUCTURE_ACTIVE",
                f"มีเหตุการณ์โครงสร้างที่ยังไม่ถูกยกเลิก {len(active)} รายการ",
                f"{len(active)} structure events are still active",
            )
        )

    if invalidated:
        state = "INVALIDATED"
    elif pending is not None:
        state = "VALUE_TRANSITION"
    elif events and events[-1].kind in ("BOS", "CHOCH") and events[-1].close_confirmed:
        labels = {swing.label for swing in swings}
        pattern_complete = ({"HH", "HL"} <= labels) or ({"LH", "LL"} <= labels)
        state = "STRUCTURE_CONFIRMED" if pattern_complete else "CLOSE_CONFIRMED"
    else:
        state = "UNCONFIRMED"

    direction = structure_direction(confirmed_high, confirmed_low)
    parent_id = None
    if confirmed_high is not None and confirmed_low is not None:
        parent_id = f"LEG-{confirmed_low.swing_id}-{confirmed_high.swing_id}"

    if direction == "up" and confirmed_low is not None:
        invalidation_rule = (
            f"a close below {confirmed_low.price:.4f} "
            f"(swing {confirmed_low.swing_id}) invalidates the bullish structure"
        )
    elif direction == "down" and confirmed_high is not None:
        invalidation_rule = (
            f"a close above {confirmed_high.price:.4f} "
            f"(swing {confirmed_high.swing_id}) invalidates the bearish structure"
        )
    else:
        invalidation_rule = "no confirmed structure, so no invalidation level"

    if not events:
        reasons.append(
            Reason(
                "STRUCTURE_NO_BREAK",
                "ยังไม่มีการปิดทะลุระดับ swing ที่ยืนยันแล้ว",
                "no closed bar has broken a confirmed swing level yet",
            )
        )

    return result(
        state=state,
        direction=direction,
        swings=swings,
        events=tuple(events),
        active_structures=active,
        parent_structure_id=parent_id,
        invalidation_rule=invalidation_rule,
        reasons=tuple(reasons),
    )
