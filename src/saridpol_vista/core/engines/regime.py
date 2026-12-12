"""Engine 01 — Market Regime.

Four evidence families (EMA stack, VWAP slope, swing structure, Heikin-Ashi
persistence). One family can never set a trend: the trend needs at least
``min_evidence_families`` agreeing families (INV-01).
"""

from __future__ import annotations

import math

from ..indicators.ema import ema_series
from ..indicators.heikin_ashi import ha_persistence, ha_series
from ..indicators.series import atr_series, mean_of, vwap_series
from ..indicators.vwap import vwap_slope_atr
from ..models import (
    MarketContext,
    Reason,
    RegimeEvidence,
    RegimeResult,
    input_snapshot_id,
    select_view,
    usable_bars,
)
from ..types import EPS, clamp
from .structure import detect_swings, label_swings, structure_direction

ENGINE_ID = "E01"
ENGINE_VERSION = "1.0.0"

EVIDENCE_FLOOR = 0.10
VOLATILITY_LOW = 0.70
VOLATILITY_HIGH = 1.30
VOLATILITY_EXTREME = 2.00


def _classify_volatility(ratio: float) -> str:
    if ratio < VOLATILITY_LOW:
        return "low"
    if ratio < VOLATILITY_HIGH:
        return "normal"
    if ratio < VOLATILITY_EXTREME:
        return "high"
    return "extreme"


def evaluate(ctx: MarketContext, cfg, indicators=None) -> RegimeResult:
    atr_period = int(getattr(indicators, "atr_period", 14))
    ema_fast_period = int(getattr(indicators, "ema_fast", 20))
    ema_slow_period = int(getattr(indicators, "ema_slow", 50))
    slope_lookback = int(getattr(indicators, "vwap_slope_lookback", 10))
    reset = str(getattr(indicators, "vwap_session_reset", "session"))

    threshold = float(getattr(cfg, "trend_threshold", 0.45))
    min_families = int(getattr(cfg, "min_evidence_families", 3))
    expansion_ratio = float(getattr(cfg, "volatility_expansion_ratio", 1.6))
    transition_lookback = int(getattr(cfg, "transition_lookback", 5))
    abnormal_atr = float(getattr(cfg, "abnormal_atr_multiple", 4.0))
    weights = dict(getattr(cfg, "weights", {}) or {})
    weight_total = sum(weights.values()) or 1.0

    sessions = tuple(getattr(ctx.spec, "sessions", ()) or ())
    effective_reset = reset if sessions or reset != "session" else "day"

    view = select_view(ctx, ("context", "setup", "entry", "structure", "macro"))
    bars = usable_bars(view, ctx.decision_time)
    snapshot = input_snapshot_id(
        ENGINE_ID,
        ctx.symbol,
        ctx.decision_time,
        bars,
        (ema_fast_period, ema_slow_period, atr_period, threshold, min_families),
    )
    timeframe = view.timeframe if view is not None else ""

    def invalid(code: str, text_th: str, text_en: str) -> RegimeResult:
        return RegimeResult(
            engine_id=ENGINE_ID,
            engine_version=ENGINE_VERSION,
            symbol=ctx.symbol,
            decision_time=ctx.decision_time,
            input_snapshot_id=snapshot,
            reasons=(Reason(code, text_th, text_en, "block"),),
            valid=False,
            timeframe=timeframe,
            regime="abnormal",
            trend_direction="none",
            trend_strength=0,
            volatility_state="extreme",
            confidence=0.0,
            evidence=(),
            invalidation_conditions=("wait for enough closed bars",),
        )

    needed = max(ema_slow_period + 2, atr_period + 3, slope_lookback + 3)
    if len(bars) < needed:
        return invalid(
            "REGIME_INSUFFICIENT_BARS",
            f"ข้อมูลไม่พอ: ต้องมีอย่างน้อย {needed} แท่งปิด",
            f"need at least {needed} closed bars",
        )

    fast = ema_series([bar.close for bar in bars], ema_fast_period)
    slow = ema_series([bar.close for bar in bars], ema_slow_period)
    atrs = atr_series(bars, atr_period)
    points = vwap_series(bars, sessions, tz=ctx.timezone, reset=effective_reset)
    slopes = vwap_slope_atr(points, atrs, slope_lookback)
    ha_bars = ha_series(bars, "synthetic")
    persistence = ha_persistence(ha_bars, 5)

    last = len(bars) - 1
    if atrs[last] is None or atrs[last] <= 0 or fast[last] is None or slow[last] is None:
        return invalid(
            "REGIME_INDICATOR_NOT_READY",
            "อินดิเคเตอร์ยังไม่พร้อม (ATR/EMA)",
            "an indicator is not ready yet (ATR/EMA)",
        )

    atr = atrs[last]
    atr_mean = mean_of(atrs, 50)
    atr_ratio = atr / max(atr_mean or atr, EPS)

    swing_strength = 2
    swings = label_swings(detect_swings(bars, swing_strength))
    confirmed_high = next((s for s in reversed(swings) if s.kind == "high"), None)
    confirmed_low = next((s for s in reversed(swings) if s.kind == "low"), None)
    direction = structure_direction(confirmed_high, confirmed_low)

    raw_scores = {
        "ema": math.tanh((fast[last] - slow[last]) / max(atr, EPS)),
        "slope": math.tanh((slopes[last] or 0.0) * 5.0),
        "struct": 1.0 if direction == "up" else (-1.0 if direction == "down" else 0.0),
        "ha": (ha_bars[-1].direction or 0) * (persistence[-1] or 0.0),
    }
    weighted = {
        family: raw_scores[family] * float(weights.get(family, 0.0))
        for family in raw_scores
    }
    trend_score = sum(weighted.values()) / weight_total
    trend_strength = int(round(clamp(abs(trend_score) * 100.0, 0.0, 100.0)))

    sign = 1 if trend_score > 0 else (-1 if trend_score < 0 else 0)
    evidence: list[RegimeEvidence] = []
    agree_count = 0
    for family in ("ema", "slope", "struct", "ha"):
        score = weighted[family]
        agrees = sign != 0 and abs(raw_scores[family]) >= EVIDENCE_FLOOR and (
            (score > 0 and sign > 0) or (score < 0 and sign < 0)
        )
        if agrees:
            agree_count += 1
        evidence.append(
            RegimeEvidence(
                family=family,
                score=round(score, 6),
                agrees=agrees,
                detail=f"raw {raw_scores[family]:+.3f}, weight {weights.get(family, 0.0)}",
            )
        )

    volatility_state = _classify_volatility(atr_ratio)
    reasons: list[Reason] = []

    # Sign change of the price/value families inside the lookback window.
    transition = False
    start = max(ema_slow_period, atr_period, slope_lookback, last - transition_lookback)
    previous_sign = 0
    for index in range(start, last + 1):
        if fast[index] is None or slow[index] is None or atrs[index] is None or atrs[index] <= 0:
            continue
        partial = (
            float(weights.get("ema", 0.0))
            * math.tanh((fast[index] - slow[index]) / atrs[index])
            + float(weights.get("slope", 0.0))
            * math.tanh((slopes[index] or 0.0) * 5.0)
        )
        current_sign = 1 if partial > 0 else (-1 if partial < 0 else 0)
        if current_sign != 0 and previous_sign != 0 and current_sign != previous_sign:
            transition = True
        if current_sign != 0:
            previous_sign = current_sign

    if atr_ratio >= abnormal_atr:
        regime = "abnormal"
        trend_direction = "none"
        valid = False
        reasons.append(
            Reason(
                "REGIME_ABNORMAL",
                f"ATR สูงผิดปกติ ({atr_ratio:.2f} เท่าของค่าเฉลี่ย) ระงับการสร้าง setup",
                f"ATR is abnormal ({atr_ratio:.2f} times its mean); new setups are blocked",
                "block",
            )
        )
    elif sign != 0 and abs(trend_score) >= threshold and agree_count >= min_families:
        regime = "trend_up" if sign > 0 else "trend_down"
        trend_direction = "up" if sign > 0 else "down"
        valid = True
        reasons.append(
            Reason(
                "REGIME_TREND_UP" if sign > 0 else "REGIME_TREND_DOWN",
                (
                    f"ตลาดเป็นเทรนด์{'ขึ้น' if sign > 0 else 'ลง'} "
                    f"(คะแนน {trend_score:+.2f}, หลักฐานเห็นพ้อง {agree_count} กลุ่ม)"
                ),
                (
                    f"the market is in a {'bullish' if sign > 0 else 'bearish'} trend "
                    f"(score {trend_score:+.2f}, {agree_count} agreeing families)"
                ),
            )
        )
    elif atr_ratio >= expansion_ratio:
        regime = "volatility_expansion"
        trend_direction = "none"
        valid = True
        reasons.append(
            Reason(
                "REGIME_VOLATILITY_EXPANSION",
                f"ความผันผวนขยายตัว ({atr_ratio:.2f} เท่า) แต่ทิศทางยังไม่ชัด",
                f"volatility is expanding ({atr_ratio:.2f} times the mean) without a clear direction",
                "warn",
            )
        )
    elif transition:
        regime = "transition"
        trend_direction = "none"
        valid = True
        reasons.append(
            Reason(
                "REGIME_TRANSITION",
                f"ทิศทางกลับตัวภายใน {transition_lookback} แท่งล่าสุด",
                f"the direction changed inside the last {transition_lookback} bars",
                "warn",
            )
        )
    else:
        regime = "range"
        trend_direction = "none"
        valid = True
        reasons.append(
            Reason(
                "REGIME_RANGE",
                f"ตลาดแกว่ง ไม่มีหลักฐานพอสำหรับเทรนด์ (คะแนน {trend_score:+.2f})",
                f"the market ranges; the evidence is not strong enough for a trend (score {trend_score:+.2f})",
            )
        )

    confidence = round(
        (agree_count / 4.0) * min(1.0, abs(trend_score) / max(threshold, EPS)), 4
    )
    if regime == "abnormal":
        confidence = 0.0

    invalidation_conditions = (
        f"trend score below {threshold:.2f} on a closed bar",
        "volatility ratio below 1.00",
        f"direction change inside {transition_lookback} bars",
    )
    if regime == "abnormal":
        invalidation_conditions = (f"ATR ratio below {abnormal_atr:.2f}",)

    if agree_count < min_families and regime.startswith("trend"):
        reasons.append(
            Reason(
                "REGIME_EVIDENCE_INSUFFICIENT",
                "หลักฐานเห็นพ้องไม่ถึงเกณฑ์ขั้นต่ำ",
                "fewer evidence families agree than the minimum",
                "block",
            )
        )

    return RegimeResult(
        engine_id=ENGINE_ID,
        engine_version=ENGINE_VERSION,
        symbol=ctx.symbol,
        decision_time=ctx.decision_time,
        input_snapshot_id=snapshot,
        reasons=tuple(reasons),
        valid=valid,
        timeframe=timeframe,
        regime=regime,
        trend_direction=trend_direction,
        trend_strength=trend_strength,
        volatility_state=volatility_state,
        confidence=confidence,
        evidence=tuple(evidence),
        invalidation_conditions=invalidation_conditions,
    )
