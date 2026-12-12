"""Engine 01 — Market Regime.

Four evidence families (EMA stack, VWAP slope, swing structure, Heikin-Ashi
persistence). One family can never set a trend: the trend needs at least
``min_evidence_families`` agreeing families (INV-01).

Audit additions:
- F-05: spread anomaly detection from a median baseline. It is independent of
  the ATR classification, and missing spread data is reported as missing, never
  as normal.
- EMA 200: ``indicators.ema_trend`` is now consumed as macro-trend evidence and
  as a trend filter (a trend against the macro trend is downgraded).
"""

from __future__ import annotations

import math
from statistics import median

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
ENGINE_VERSION = "1.1.0"

EVIDENCE_FLOOR = 0.10
VOLATILITY_LOW = 0.70
VOLATILITY_HIGH = 1.30
VOLATILITY_EXTREME = 2.00


def macro_conflict(macro_trend: str, direction: str) -> bool:
    """True when a short-term trend claim opposes a known macro trend."""

    if macro_trend not in ("up", "down") or direction not in ("up", "down"):
        return False
    return macro_trend != direction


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
    ema_trend_period = int(getattr(indicators, "ema_trend", 200))
    slope_lookback = int(getattr(indicators, "vwap_slope_lookback", 10))
    reset = str(getattr(indicators, "vwap_session_reset", "session"))

    threshold = float(getattr(cfg, "trend_threshold", 0.45))
    min_families = int(getattr(cfg, "min_evidence_families", 3))
    expansion_ratio = float(getattr(cfg, "volatility_expansion_ratio", 1.6))
    transition_lookback = int(getattr(cfg, "transition_lookback", 5))
    abnormal_atr = float(getattr(cfg, "abnormal_atr_multiple", 4.0))
    abnormal_spread = float(getattr(cfg, "abnormal_spread_multiple", 5.0))
    spread_window = int(getattr(cfg, "spread_baseline_bars", 60))
    spread_min_samples = int(getattr(cfg, "spread_baseline_min_samples", 20))
    macro_filter = bool(getattr(cfg, "macro_trend_filter", True))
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
        (
            ema_fast_period,
            ema_slow_period,
            ema_trend_period,
            atr_period,
            threshold,
            min_families,
            spread_window,
            abnormal_spread,
        ),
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

    closes = [bar.close for bar in bars]
    fast = ema_series(closes, ema_fast_period)
    slow = ema_series(closes, ema_slow_period)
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
    price = float(closes[last])

    # -- EMA 200 macro trend (audit: the declared ema_trend must be used) ---
    macro_trend = "unknown"
    macro_ema: float | None = None
    if len(bars) >= ema_trend_period:
        trend_series = ema_series(closes, ema_trend_period)
        macro_ema = trend_series[last]
        if macro_ema is not None:
            if price > macro_ema:
                macro_trend = "up"
            elif price < macro_ema:
                macro_trend = "down"
            else:
                macro_trend = "flat"

    # -- spread anomaly, independent from ATR volatility --------------------
    spread = getattr(ctx, "spread", None)
    spread_state = "missing"
    spread_ratio: float | None = None
    spread_median: float | None = None
    current_spread = getattr(spread, "current", None)
    if current_spread is not None:
        history = [
            value
            for value in (getattr(spread, "history", ()) or ())[-max(spread_window, 1):]
            if value is not None
        ]
        if len(history) < max(spread_min_samples, 1):
            spread_state = "no_baseline"
        else:
            spread_median = float(median(history))
            if spread_median <= 0:
                spread_state = "no_baseline"
            else:
                spread_ratio = round(float(current_spread) / spread_median, 4)
                spread_state = "abnormal" if spread_ratio >= abnormal_spread else "normal"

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

    atr_abnormal = atr_ratio >= abnormal_atr
    spread_abnormal = spread_state == "abnormal"
    valid = True
    trend_direction = "none"

    if atr_abnormal or spread_abnormal:
        regime = "abnormal"
        valid = False
        if atr_abnormal:
            reasons.append(
                Reason(
                    "REGIME_ABNORMAL",
                    f"ATR สูงผิดปกติ ({atr_ratio:.2f} เท่าของค่าเฉลี่ย) ระงับการสร้าง setup",
                    f"ATR is abnormal ({atr_ratio:.2f} times its mean); new setups are blocked",
                    "block",
                )
            )
        if spread_abnormal:
            reasons.append(
                Reason(
                    "REGIME_ABNORMAL_SPREAD",
                    f"สเปรดกว้างผิดปกติ ({spread_ratio:.2f} เท่าของค่ามัธยฐาน) ระงับการสร้าง setup",
                    f"the spread is abnormal ({spread_ratio:.2f} times the median); "
                    f"new setups are blocked",
                    "block",
                )
            )
    elif sign != 0 and abs(trend_score) >= threshold and agree_count >= min_families:
        blocked_by_macro = macro_filter and macro_conflict(
            macro_trend, "up" if sign > 0 else "down"
        )
        if blocked_by_macro:
            regime = "transition"
            trend_direction = "none"
            reasons.append(
                Reason(
                    "REGIME_TREND_AGAINST_MACRO",
                    (
                        f"เทรนด์ระยะสั้นสวนทางเทรนด์มหภาค (ราคาอยู่"
                        f"{'เหนือ' if macro_trend == 'up' else 'ใต้'} EMA{ema_trend_period}) "
                        "จึงลดสถานะเป็น transition"
                    ),
                    (
                        f"the short-term trend opposes the macro trend (price is "
                        f"{'above' if macro_trend == 'up' else 'below'} "
                        f"EMA{ema_trend_period}), so the regime drops to transition"
                    ),
                    "warn",
                )
            )
        else:
            regime = "trend_up" if sign > 0 else "trend_down"
            trend_direction = "up" if sign > 0 else "down"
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
        reasons.append(
            Reason(
                "REGIME_RANGE",
                f"ตลาดแกว่ง ไม่มีหลักฐานพอสำหรับเทรนด์ (คะแนน {trend_score:+.2f})",
                f"the market ranges; the evidence is not strong enough for a trend "
                f"(score {trend_score:+.2f})",
            )
        )

    if spread_state == "missing":
        reasons.append(
            Reason(
                "REGIME_SPREAD_UNKNOWN",
                "ไม่มีข้อมูลสเปรด จึงตรวจความผิดปกติของสเปรดไม่ได้",
                "no spread data was supplied, so the spread anomaly test did not run",
                "warn",
            )
        )
    elif spread_state == "no_baseline":
        reasons.append(
            Reason(
                "REGIME_SPREAD_BASELINE_SHORT",
                f"ข้อมูลสเปรดย้อนหลังไม่ถึง {spread_min_samples} ตัวอย่าง จึงยังไม่ตัดสิน",
                f"fewer than {spread_min_samples} spread samples, so no verdict is made",
                "warn",
            )
        )
    elif spread_state == "normal":
        reasons.append(
            Reason(
                "REGIME_SPREAD_NORMAL",
                f"สเปรดปกติ ({spread_ratio:.2f} เท่าของค่ามัธยฐาน)",
                f"the spread is normal ({spread_ratio:.2f} times the median)",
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
        f"spread above {abnormal_spread:.2f} times the median",
    )
    if regime == "abnormal":
        invalidation_conditions = (
            f"ATR ratio below {abnormal_atr:.2f}",
            f"spread ratio below {abnormal_spread:.2f}",
        )
    if macro_trend != "unknown":
        invalidation_conditions = invalidation_conditions + (
            f"price crossing EMA{ema_trend_period} at {macro_ema:.4f}",
        )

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
        macro_trend=macro_trend,
        macro_ema=round(macro_ema, 6) if macro_ema is not None else None,
        spread_state=spread_state,
        spread_ratio=spread_ratio,
        spread_median=spread_median,
    )
