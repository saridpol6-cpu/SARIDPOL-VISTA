"""Session VWAP, anchored VWAP and VWAP slope (formula spec sections 4-6)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, tzinfo

from ...errors import DataIntegrityError
from ..types import EPS, BarLike, SessionLike
from .sessions import session_key

RESET_MODES = ("session", "day", "none")


@dataclass(frozen=True)
class VWAPPoint:
    """A VWAP value with the volume and bar count behind it."""

    value: float
    volume: float
    bars: int
    session_key: object | None = None


class SessionVWAP:
    """Streaming VWAP that resets at a session start, a day start, or never.

    Bars with zero volume are skipped, never zero-filled. A bar outside every
    configured session publishes no value and clears the accumulator.
    """

    def __init__(
        self,
        sessions: Sequence[SessionLike] = (),
        *,
        tz: tzinfo,
        reset: str = "session",
    ) -> None:
        if reset not in RESET_MODES:
            raise ValueError(f"reset must be one of {RESET_MODES}, got {reset!r}")
        self.sessions = tuple(sessions)
        self.tz = tz
        self.reset = reset
        self._key: object | None = None
        self._tpv = 0.0
        self._volume = 0.0
        self._count = 0
        self._last: VWAPPoint | None = None

    def _key_for(self, bar: BarLike) -> object | None:
        if self.reset == "none":
            return "all"
        moment = bar.open_time
        if self.reset == "day":
            return moment.astimezone(self.tz).date()
        return session_key(moment, self.sessions, self.tz)

    def update(self, bar: BarLike) -> VWAPPoint | None:
        key = self._key_for(bar)
        if key is None:
            # Outside the trading session: publish nothing, drop the accumulator.
            self._key = None
            self._tpv = 0.0
            self._volume = 0.0
            self._count = 0
            self._last = None
            return None

        if key != self._key:
            self._key = key
            self._tpv = 0.0
            self._volume = 0.0
            self._count = 0
            self._last = None

        volume = float(bar.volume)
        if volume <= 0:
            return self._last

        typical = (float(bar.high) + float(bar.low) + float(bar.close)) / 3.0
        self._tpv += typical * volume
        self._volume += volume
        self._count += 1
        self._last = VWAPPoint(
            value=self._tpv / max(self._volume, EPS),
            volume=self._volume,
            bars=self._count,
            session_key=key,
        )
        return self._last

    @property
    def last(self) -> VWAPPoint | None:
        return self._last

    @property
    def session(self) -> object | None:
        return self._key


def session_vwap(
    bars: Sequence[BarLike],
    sessions: Sequence[SessionLike] = (),
    *,
    tz: tzinfo,
    reset: str = "session",
) -> tuple[VWAPPoint | None, ...]:
    calc = SessionVWAP(sessions, tz=tz, reset=reset)
    return tuple(calc.update(bar) for bar in bars)


def _is_closed_at(bar: BarLike, as_of: datetime) -> bool:
    return bar.close_time <= as_of


def anchored_vwap(
    bars: Sequence[BarLike],
    anchor: BarLike | int,
    *,
    as_of: datetime,
    invalidated_at: datetime | None = None,
) -> VWAPPoint | None:
    """Anchored VWAP from a closed anchor bar up to ``as_of``.

    Rules (formula spec section 5):
    - the anchor bar must be present and closed at ``as_of``;
    - bars later than ``as_of`` are never used;
    - an invalidated anchor returns None (the value is dropped, not moved to a
      different anchor);
    - zero-volume bars are skipped.
    """

    if as_of.tzinfo is None:
        raise DataIntegrityError("as_of must be timezone-aware")

    if isinstance(anchor, int):
        if anchor < 0 or anchor >= len(bars):
            raise DataIntegrityError(f"anchor index {anchor} is outside the bar sequence")
        anchor_index = anchor
    else:
        anchor_index = next(
            (index for index, bar in enumerate(bars) if bar.open_time == anchor.open_time),
            -1,
        )
        if anchor_index < 0:
            raise DataIntegrityError(
                f"anchor bar {anchor.open_time.isoformat()} is not in the bar sequence"
            )

    anchor_bar = bars[anchor_index]
    if not _is_closed_at(anchor_bar, as_of):
        raise DataIntegrityError(
            f"anchor bar {anchor_bar.open_time.isoformat()} is not closed at "
            f"{as_of.isoformat()}"
        )
    if invalidated_at is not None:
        return None

    tpv = 0.0
    volume_sum = 0.0
    count = 0
    for bar in bars[anchor_index:]:
        if bar.open_time < anchor_bar.open_time:
            continue
        if not _is_closed_at(bar, as_of):
            break
        volume = float(bar.volume)
        if volume <= 0:
            continue
        typical = (float(bar.high) + float(bar.low) + float(bar.close)) / 3.0
        tpv += typical * volume
        volume_sum += volume
        count += 1

    if count == 0:
        return None
    return VWAPPoint(
        value=tpv / max(volume_sum, EPS),
        volume=volume_sum,
        bars=count,
        session_key=None,
    )


def vwap_slope_atr(
    points: Sequence[VWAPPoint | None],
    atr_values: Sequence[float | None],
    lookback: int = 10,
) -> tuple[float | None, ...]:
    """``(VWAP[t] - VWAP[t-k]) / (k * ATR[t])`` with session-boundary guards."""

    if lookback < 1:
        raise ValueError("lookback must be >= 1")
    if len(points) != len(atr_values):
        raise ValueError("points and atr_values must be aligned")

    out: list[float | None] = []
    for index, point in enumerate(points):
        if index < lookback:
            out.append(None)
            continue
        previous = points[index - lookback]
        atr = atr_values[index]
        if point is None or previous is None or atr is None or atr <= 0:
            out.append(None)
            continue
        if point.session_key != previous.session_key:
            out.append(None)  # do not compare across a session reset
            continue
        out.append((point.value - previous.value) / (lookback * max(atr, EPS)))
    return tuple(out)
