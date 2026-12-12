"""Engine 03 — Structural Intelligence.

Swing detection, HH/HL/LH/LL labels, break of structure, change of character,
liquidity sweep, failed breakout, parent structure, the parent impulse leg and
the structure state machine (docs/state-machines.md section 2).

Look-ahead rule: a swing exists only from the close of bar ``i + strength``.
Every event carries ``confirmation_time``.

Audit F-03 rules:
- the state is confirmed from the *current* swing sequence (the newest high/low
  pair), never from labels left over from older swings;
- a BOS/CHOCH carries the parent structure id and the swing id whose level was
  broken, so it can be traced back to one parent structure.
"""

from __future__ import annotations

from ..indicators.series import atr_series
from ..models import (
    ImpulseLeg,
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
ENGINE_VERSION = "1.1.0"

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


def parent_structure_id(high: SwingPoint | None, low: SwingPoint | None) -> str | None:
    """Stable id of the structure built from one high/low pair."""

    if high is None or low is None:
        return None
    return f"LEG-{low.swing_id}-{high.swing_id}"


def latest_impulse_leg(swings: tuple[SwingPoint, ...]) -> ImpulseLeg | None:
    """Return the current parent impulse leg, or None when it is not clear.

    The leg comes from the newest swing and the opposite swing before it. A
    leg that contradicts the current sequence (a lower high in an up leg, a
    higher low in a down leg) is not returned, so an old HH/HL pair can never
    anchor a new structure (audit F-03 and F-04).
    """

    if not swings:
        return None

    latest_high = next((swing for swing in reversed(swings) if swing.kind == "high"), None)
    latest_low = next((swing for swing in reversed(swings) if swing.kind == "low"), None)
    direction = structure_direction(latest_high, latest_low)
    if direction == "none":
        # No complete label pair yet: follow the newest swing, never bar order
        # alone, and still reject a leg that contradicts the last labels.
        direction = "up" if swings[-1].kind == "high" else "down"

    if direction == "up":
        if latest_high is None:
            return None
        reference = next(
            (
                swing
                for swing in reversed(swings)
                if swing.kind == "low" and swing.bar_index < latest_high.bar_index
            ),
            None,
        )
        if reference is None:
            return None
        if latest_high.label == "LH" or reference.label == "LL":
            return None
        start, end = reference, latest_high
    else:
        if latest_low is None:
            return None
        reference = next(
            (
                swing
                for swing in reversed(swings)
                if swing.kind == "high" and swing.bar_index < latest_low.bar_index
            ),
            None,
        )
        if reference is None:
            return None
        if latest_low.label == "HL" or reference.label == "HH":
            return None
        start, end = reference, latest_low

    return ImpulseLeg(
        leg_id=f"LEG-{start.swing_id}-{end.swing_id}",
        direction=direction,
        start_swing_id=start.swing_id,
        end_swing_id=end.swing_id,
        start_price=start.price,
        end_price=end.price,
        start_bar_index=start.bar_index,
        end_bar_index=end.bar_index,
        start_time=start.event_time,
        end_time=end.event_time,
        confirmation_time=max(start.confirmation_time, end.confirmation_time),
    )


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
            parent_leg=None,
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
    invalidated_at = None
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
        parent_id = parent_structure_id(confirmed_high, confirmed_low)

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
                    parent_structure_id=parent_id,
                    swing_id=confirmed_low.swing_id,
                )
            )
            invalidated = True
            invalidated_at = bar.close_time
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
                    parent_structure_id=parent_id,
                    swing_id=confirmed_high.swing_id,
                )
            )
            invalidated = True
            invalidated_at = bar.close_time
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
                            parent_structure_id=pending["parent_id"],
                            swing_id=pending["swing_id"],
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
                        parent_structure_id=pending["parent_id"],
                        swing_id=pending["swing_id"],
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
                        parent_structure_id=parent_id,
                        swing_id=level_swing.swing_id,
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
                            parent_structure_id=parent_id,
                            swing_id=level_swing.swing_id,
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
                        "parent_id": parent_id,
                        "swing_id": level_swing.swing_id,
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

    leg = latest_impulse_leg(swings)
    if leg is not None and not invalidated:
        for bar in bars[leg.end_bar_index + 1:]:
            beyond = (
                bar.close < leg.start_price
                if leg.direction == "up"
                else bar.close > leg.start_price
            )
            if beyond:
                invalidated_at = bar.close_time
                break
    if leg is not None and (invalidated or invalidated_at is not None):
        leg = ImpulseLeg(
            leg_id=leg.leg_id,
            direction=leg.direction,
            start_swing_id=leg.start_swing_id,
            end_swing_id=leg.end_swing_id,
            start_price=leg.start_price,
            end_price=leg.end_price,
            start_bar_index=leg.start_bar_index,
            end_bar_index=leg.end_bar_index,
            start_time=leg.start_time,
            end_time=leg.end_time,
            confirmation_time=leg.confirmation_time,
            valid=False,
            invalidated_at=invalidated_at,
        )

    direction = leg.direction if leg is not None else "none"
    last_confirmed_event = next(
        (event for event in reversed(events) if event.close_confirmed and event.kind in ("BOS", "CHOCH")),
        None,
    )
    sequence_matches = (
        leg is not None
        and last_confirmed_event is not None
        and last_confirmed_event.direction == leg.direction
    )
    state_after_break = last_confirmed_event is not None

    if invalidated:
        state = "INVALIDATED"
    elif pending is not None:
        state = "VALUE_TRANSITION"
    elif sequence_matches:
        state = "STRUCTURE_CONFIRMED"
    elif state_after_break:
        state = "CLOSE_CONFIRMED"
        reasons.append(
            Reason(
                "STRUCTURE_SEQUENCE_INCOMPLETE",
                "ราคาปิดยืนยันการทะลุแล้ว แต่ลำดับ swing ปัจจุบันยังไม่สอดคล้องกับทิศทาง",
                "the break is close-confirmed, but the current swing sequence does not match it yet",
                "warn",
            )
        )
    else:
        state = "UNCONFIRMED"

    parent_id = leg.leg_id if leg is not None else None

    if leg is not None and not leg.valid:
        word = "bullish" if leg.direction == "up" else "bearish"
        invalidation_rule = (
            f"a close {'below' if leg.direction == 'up' else 'above'} "
            f"{leg.start_price:.4f} (swing {leg.start_swing_id}) invalidates the {word} "
            f"structure; the parent leg {leg.leg_id} is invalidated now"
        )
    elif leg is not None and leg.direction == "up":
        invalidation_rule = (
            f"a close below {leg.start_price:.4f} "
            f"(swing {leg.start_swing_id}) invalidates the bullish structure, parent leg {leg.leg_id}"
        )
    elif leg is not None:
        invalidation_rule = (
            f"a close above {leg.start_price:.4f} "
            f"(swing {leg.start_swing_id}) invalidates the bearish structure, parent leg {leg.leg_id}"
        )
    else:
        invalidation_rule = "no confirmed parent leg, so no invalidation level"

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
        parent_leg=leg,
    )
