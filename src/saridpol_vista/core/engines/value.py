"""Engine 02 — Market Value Intelligence.

Session/anchored VWAP, VWAP slope, value acceptance and migration, VAS.
All inputs are closed bars (docs/formula-specification.md sections 4-7).
"""

from __future__ import annotations

from ..indicators.series import atr_series, mean_of, vwap_series
from ..indicators.vwap import anchored_vwap, vwap_slope_atr
from ..models import (
    MarketContext,
    Reason,
    ValueResult,
    input_snapshot_id,
    select_view,
    usable_bars,
)
from ..types import EPS, clamp

ENGINE_ID = "E02"
ENGINE_VERSION = "1.0.0"

SLOPE_FLAT_THRESHOLD = 0.05
NEUTRAL_COMPONENT = 0.5
VALUE_BAND_ATR = 0.5
COMPONENT_ORDER = ("accept", "distance", "slope", "continuity", "zone")


def _rounded(value: float) -> float:
    return round(value, 6)


def normalized_weights(weights) -> tuple[dict[str, float], float]:
    """Normalize component weights and reject invalid configurations.

    Audit F-06: every component weight must be present, finite and not
    negative, and the total must be above zero. The engine normalizes them so
    the score stays in [0, 1] for any valid weight set.
    """

    values = dict(weights or {})
    missing = [key for key in COMPONENT_ORDER if key not in values]
    if missing:
        raise ValueError(f"value.weights is missing: {', '.join(missing)}")
    for key in COMPONENT_ORDER:
        weight = values[key]
        if isinstance(weight, bool) or not isinstance(weight, (int, float)):
            raise ValueError(f"value.weights.{key} must be a number")
        if weight != weight or weight in (float("inf"), float("-inf")):
            raise ValueError(f"value.weights.{key} must be finite")
        if weight < 0:
            raise ValueError(f"value.weights.{key} must be >= 0")
    total = sum(float(values[key]) for key in COMPONENT_ORDER)
    if total <= 0:
        raise ValueError("value.weights must sum to more than zero")
    normalized = {key: float(values[key]) / total for key in COMPONENT_ORDER}
    return normalized, total


def evaluate(ctx: MarketContext, cfg, indicators=None) -> ValueResult:
    atr_period = int(getattr(indicators, "atr_period", 14))
    slope_lookback = int(getattr(indicators, "vwap_slope_lookback", 10))
    reset = str(getattr(indicators, "vwap_session_reset", "session"))
    window = int(getattr(cfg, "window", 20))
    distance_cap = float(getattr(cfg, "distance_cap_atr", 2.0))
    slope_cap = float(getattr(cfg, "slope_cap", 0.25))
    zone_cap = int(getattr(cfg, "zone_cap", 4))
    accept_threshold = float(getattr(cfg, "accept_threshold", 0.55))
    balanced_band = float(getattr(cfg, "balanced_band", 0.20))
    weights = dict(getattr(cfg, "weights", {}) or {})
    normalized, weight_total = normalized_weights(weights)

    sessions = tuple(getattr(ctx.spec, "sessions", ()) or ())
    view = select_view(ctx, ("entry", "setup", "context"))
    bars = usable_bars(view, ctx.decision_time)
    snapshot = input_snapshot_id(
        ENGINE_ID,
        ctx.symbol,
        ctx.decision_time,
        bars,
        (reset, window, atr_period, slope_lookback),
    )
    timeframe = view.timeframe if view is not None else ""

    reasons: list[Reason] = []
    effective_reset = reset
    if reset == "session" and not sessions:
        effective_reset = "day"
        reasons.append(
            Reason(
                "VALUE_NO_SESSIONS_DAY_RESET",
                "ไม่มีข้อมูล session จึงใช้การรีเซ็ต VWAP รายวันแทน",
                "no session data, so VWAP resets daily instead",
                "warn",
            )
        )

    def invalid(code: str, text_th: str, text_en: str) -> ValueResult:
        return ValueResult(
            engine_id=ENGINE_ID,
            engine_version=ENGINE_VERSION,
            symbol=ctx.symbol,
            decision_time=ctx.decision_time,
            input_snapshot_id=snapshot,
            reasons=tuple(reasons) + (Reason(code, text_th, text_en, "block"),),
            valid=False,
            timeframe=timeframe,
            vas=0.0,
            reference_vwap=None,
            anchored_vwap=None,
            vwap_slope_atr=None,
            distance_atr=None,
            bars_above=0,
            bars_below=0,
            state="unknown",
            value_zones=(),
            migration="flat",
        )

    needed = max(window + 2, atr_period + 2, slope_lookback + 2)
    if len(bars) < needed:
        return invalid(
            "VALUE_INSUFFICIENT_BARS",
            f"ข้อมูลไม่พอ: ต้องมีอย่างน้อย {needed} แท่งปิด",
            f"need at least {needed} closed bars",
        )

    points = vwap_series(bars, sessions, tz=ctx.timezone, reset=effective_reset)
    atrs = atr_series(bars, atr_period)
    slopes = vwap_slope_atr(points, atrs, slope_lookback)

    last = len(bars) - 1
    if points[last] is None or atrs[last] is None or atrs[last] <= 0:
        return invalid(
            "VALUE_NO_VWAP",
            "ยังไม่มีค่า VWAP ของ session ที่ปิดแล้ว",
            "no closed-bar VWAP value is available",
        )

    atr = atrs[last]
    price = float(bars[last].close)
    reference = points[last].value
    distance_atr = (price - reference) / max(atr, EPS)
    slope = slopes[last]

    indices = [
        index
        for index in range(max(0, last - window + 1), last + 1)
        if points[index] is not None and atrs[index] is not None and atrs[index] > 0
    ]
    if len(indices) < 2:
        return invalid(
            "VALUE_INSUFFICIENT_WINDOW",
            "หน้าต่าง VWAP สั้นเกินไป",
            "the VWAP window is too short",
        )

    distances = [
        (float(bars[index].close) - points[index].value) / max(atrs[index], EPS)
        for index in indices
    ]
    bars_above = sum(1 for value in distances if value > 0)
    bars_below = sum(1 for value in distances if value < 0)
    side = 1 if distance_atr > 0 else (-1 if distance_atr < 0 else 0)
    c_accept = (bars_above if side >= 0 else bars_below) / len(distances)
    c_distance = 1.0 - min(abs(distance_atr) / max(distance_cap, EPS), 1.0)
    c_slope = (
        1.0 - min(abs(slope) / max(slope_cap, EPS), 1.0) if slope is not None else NEUTRAL_COMPONENT
    )

    increases = sum(
        1
        for previous, current in zip(distances, distances[1:])
        if abs(current) > abs(previous)
    )
    pairs = max(len(distances) - 1, 1)
    c_continuity = increases / pairs

    transitions = sum(
        1
        for previous, current in zip(distances, distances[1:])
        if (previous > 0 and current < 0) or (previous < 0 and current > 0)
    )
    c_zone = 1.0 - min(transitions / max(zone_cap, 1), 1.0)

    component_scores = (
        ("accept", _rounded(c_accept)),
        ("distance", _rounded(c_distance)),
        ("slope", _rounded(c_slope)),
        ("continuity", _rounded(c_continuity)),
        ("zone", _rounded(c_zone)),
    )
    components = dict(component_scores)
    vas_side = sum(normalized[key] * components[key] for key in COMPONENT_ORDER)
    # Acceptance is the unsigned strength; VAS keeps the direction (audit F-06).
    acceptance = _rounded(clamp(vas_side, 0.0, 1.0))
    vas = _rounded(clamp(vas_side * side, -1.0, 1.0))
    directional_bias = "above" if side > 0 else ("below" if side < 0 else "none")

    # Price that sits inside the value band and flips sides repeatedly has no
    # directional acceptance behind it, so it is balanced, not accepted
    # (audit F-06). Acceptance and direction are separate scores.
    at_value_without_persistence = abs(distance_atr) <= VALUE_BAND_ATR and c_zone <= 0.0

    if abs(vas) <= balanced_band or at_value_without_persistence:
        state = "balanced"
    elif vas >= accept_threshold:
        state = "accepted_above"
    elif vas <= -accept_threshold:
        state = "accepted_below"
    else:
        state = "rejected_above" if side > 0 else "rejected_below"

    if slope is None:
        migration = "flat"
    elif slope > SLOPE_FLAT_THRESHOLD:
        migration = "rising"
    elif slope < -SLOPE_FLAT_THRESHOLD:
        migration = "falling"
    else:
        migration = "flat"

    key = points[last].session_key
    anchor_index = last
    while (
        anchor_index > 0
        and points[anchor_index - 1] is not None
        and points[anchor_index - 1].session_key == key
    ):
        anchor_index -= 1
    anchored = anchored_vwap(bars, anchor_index, as_of=ctx.decision_time)
    anchored_value = _rounded(anchored.value) if anchored is not None else None

    band = VALUE_BAND_ATR * atr
    value_zones = (
        (_rounded(reference - band), _rounded(reference)),
        (_rounded(reference), _rounded(reference + band)),
    )

    if state == "accepted_above":
        reasons.append(
            Reason(
                "VALUE_ACCEPTED_ABOVE",
                f"ราคาได้รับการยอมรับเหนือ VWAP (VAS {vas:+.2f})",
                f"price is accepted above VWAP (VAS {vas:+.2f})",
            )
        )
    elif state == "accepted_below":
        reasons.append(
            Reason(
                "VALUE_ACCEPTED_BELOW",
                f"ราคาได้รับการยอมรับใต้ VWAP (VAS {vas:+.2f})",
                f"price is accepted below VWAP (VAS {vas:+.2f})",
            )
        )
    elif state == "balanced":
        reasons.append(
            Reason(
                "VALUE_BALANCED",
                f"ราคาอยู่ใกล้มูลค่า ไม่มีขอบ (VAS {vas:+.2f})",
                f"price is balanced at value (VAS {vas:+.2f})",
            )
        )
    else:
        reasons.append(
            Reason(
                "VALUE_REJECTED_ABOVE" if state == "rejected_above" else "VALUE_REJECTED_BELOW",
                f"ราคาเหยียดออกจาก VWAP มากเกินไป (VAS {vas:+.2f})",
                f"price is stretched from VWAP (VAS {vas:+.2f})",
                "warn",
            )
        )

    if migration == "rising":
        reasons.append(
            Reason(
                "VALUE_MIGRATION_RISING",
                "VWAP กำลังยกขึ้น",
                "VWAP is rising",
            )
        )
    elif migration == "falling":
        reasons.append(
            Reason(
                "VALUE_MIGRATION_FALLING",
                "VWAP กำลังกดลง",
                "VWAP is falling",
            )
        )

    return ValueResult(
        engine_id=ENGINE_ID,
        engine_version=ENGINE_VERSION,
        symbol=ctx.symbol,
        decision_time=ctx.decision_time,
        input_snapshot_id=snapshot,
        reasons=tuple(reasons),
        valid=True,
        timeframe=timeframe,
        vas=vas,
        reference_vwap=_rounded(reference),
        anchored_vwap=anchored_value,
        vwap_slope_atr=_rounded(slope) if slope is not None else None,
        distance_atr=_rounded(distance_atr),
        bars_above=bars_above,
        bars_below=bars_below,
        state=state,
        value_zones=value_zones,
        migration=migration,
        acceptance=acceptance,
        directional_bias=directional_bias,
        component_scores=tuple(component_scores),
        weights_applied=tuple((key, _rounded(normalized[key])) for key in COMPONENT_ORDER),
    )
