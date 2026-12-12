"""Engine 05 — Candle & Momentum Intelligence.

Reads closed bars only. Heikin-Ashi values are features; they are never a
fill price (INV-08).
"""

from __future__ import annotations

from ..indicators.heikin_ashi import ha_momentum, ha_persistence, ha_series
from ..indicators.series import atr_series
from ..models import (
    CandleResult,
    MarketContext,
    Reason,
    input_snapshot_id,
    select_view,
    usable_bars,
)
from ..types import EPS

ENGINE_ID = "E05"
ENGINE_VERSION = "1.0.0"

MOMENTUM_FLOOR = 0.10


def evaluate(ctx: MarketContext, cfg, indicators=None) -> CandleResult:
    """Return Heikin-Ashi features for the entry timeframe."""

    atr_period = int(getattr(indicators, "atr_period", 14))
    window = int(getattr(cfg, "momentum_window", 5))
    seed = str(getattr(cfg, "ha_seed", "synthetic"))
    body_threshold = float(getattr(cfg, "body_ratio_threshold", 0.45))

    view = select_view(ctx, ("entry", "setup", "context"))
    bars = usable_bars(view, ctx.decision_time)
    snapshot = input_snapshot_id(
        ENGINE_ID, ctx.symbol, ctx.decision_time, bars, (seed, window, atr_period)
    )
    timeframe = view.timeframe if view is not None else ""
    needed = max(2, window + 1)

    def invalid(code: str, text_th: str, text_en: str) -> CandleResult:
        return CandleResult(
            engine_id=ENGINE_ID,
            engine_version=ENGINE_VERSION,
            symbol=ctx.symbol,
            decision_time=ctx.decision_time,
            input_snapshot_id=snapshot,
            reasons=(Reason(code, text_th, text_en, "block"),),
            valid=False,
            timeframe=timeframe,
            ha_bars=(),
            direction=0,
            body_ratio=0.0,
            upper_wick_ratio=0.0,
            lower_wick_ratio=0.0,
            consecutive_count=0,
            body_change=0.0,
            momentum=None,
            persistence=None,
        )

    if len(bars) < needed:
        return invalid(
            "CANDLE_INSUFFICIENT_BARS",
            f"ข้อมูลไม่พอ: ต้องมีอย่างน้อย {needed} แท่งปิด",
            f"need at least {needed} closed bars",
        )

    ha_bars = ha_series(bars, seed)
    atrs = atr_series(bars, atr_period)
    momentum = ha_momentum(ha_bars, atrs, window)[-1]
    persistence = ha_persistence(ha_bars, window)[-1]

    if momentum is None or persistence is None:
        return invalid(
            "CANDLE_ATR_NOT_READY",
            f"ATR {atr_period} แท่งยังไม่พร้อม จึงยังคำนวณโมเมนตัมไม่ได้",
            f"ATR({atr_period}) is not ready, so momentum is not available",
        )

    last = ha_bars[-1]
    previous = ha_bars[-2]
    previous_body = abs(previous.close - previous.open)
    body_change = (abs(last.close - last.open) - previous_body) / max(previous_body, EPS)

    reasons: list[Reason] = []
    if last.direction > 0:
        reasons.append(
            Reason("CANDLE_BULLISH", "แท่ง Heikin-Ashi ปิดเป็นขาขึ้น", "Heikin-Ashi bar closed bullish")
        )
    elif last.direction < 0:
        reasons.append(
            Reason("CANDLE_BEARISH", "แท่ง Heikin-Ashi ปิดเป็นขาลง", "Heikin-Ashi bar closed bearish")
        )
    else:
        reasons.append(
            Reason("CANDLE_FLAT", "แท่ง Heikin-Ashi ปิดแบบไม่เปลี่ยนทิศ", "Heikin-Ashi bar closed flat")
        )

    if last.body_ratio >= body_threshold:
        reasons.append(
            Reason(
                "CANDLE_STRONG_BODY",
                f"เนื้อแท่ง {last.body_ratio:.2f} ถึงเกณฑ์ {body_threshold:.2f}",
                f"body ratio {last.body_ratio:.2f} meets the threshold {body_threshold:.2f}",
            )
        )

    if momentum >= MOMENTUM_FLOOR:
        reasons.append(
            Reason(
                "CANDLE_MOMENTUM_UP",
                f"โมเมนตัมเป็นบวก ({momentum:+.2f})",
                f"momentum is positive ({momentum:+.2f})",
            )
        )
    elif momentum <= -MOMENTUM_FLOOR:
        reasons.append(
            Reason(
                "CANDLE_MOMENTUM_DOWN",
                f"โมเมนตัมเป็นลบ ({momentum:+.2f})",
                f"momentum is negative ({momentum:+.2f})",
            )
        )
    else:
        reasons.append(
            Reason(
                "CANDLE_MOMENTUM_FLAT",
                f"โมเมนตัมใกล้ศูนย์ ({momentum:+.2f})",
                f"momentum is near zero ({momentum:+.2f})",
            )
        )

    if last.consecutive_count >= 3:
        reasons.append(
            Reason(
                "CANDLE_DIRECTION_RUN",
                f"แท่งทิศเดียวกันติดกัน {last.consecutive_count} แท่ง",
                f"{last.consecutive_count} closed Heikin-Ashi bars in one direction",
            )
        )

    return CandleResult(
        engine_id=ENGINE_ID,
        engine_version=ENGINE_VERSION,
        symbol=ctx.symbol,
        decision_time=ctx.decision_time,
        input_snapshot_id=snapshot,
        reasons=tuple(reasons),
        valid=True,
        timeframe=timeframe,
        ha_bars=ha_bars,
        direction=last.direction,
        body_ratio=last.body_ratio,
        upper_wick_ratio=last.upper_wick_ratio,
        lower_wick_ratio=last.lower_wick_ratio,
        consecutive_count=last.consecutive_count,
        body_change=body_change,
        momentum=momentum,
        persistence=persistence,
    )
