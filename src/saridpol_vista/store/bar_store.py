"""Per-symbol, per-timeframe bar store. Closed bars only."""

from __future__ import annotations

from collections import deque
from datetime import datetime, timedelta

from ..data.models import Bar, timeframe_minutes
from ..errors import DataIntegrityError


class BarStore:
    """Ordered closed-bar store with duplicate and gap protection.

    A bar enters the store only when it is closed at ``now``. Callers pass
    ``now`` from a replay clock or from the wall clock outside the core.
    """

    def __init__(
        self,
        symbol: str,
        timeframe: str,
        *,
        max_bars: int | None = None,
        reject_gaps: bool = True,
        duplicate_policy: str = "error",
    ) -> None:
        if duplicate_policy not in ("error", "drop"):
            raise ValueError("duplicate_policy must be 'error' or 'drop'")
        if max_bars is not None and max_bars < 1:
            raise ValueError("max_bars must be >= 1 when given")

        self.symbol = symbol
        self.timeframe = timeframe
        self.max_bars = max_bars
        self.reject_gaps = reject_gaps
        self.duplicate_policy = duplicate_policy
        self._bars: deque[Bar] = deque(maxlen=max_bars)
        self._step = timedelta(minutes=timeframe_minutes(timeframe))

    # -- writing -----------------------------------------------------------

    def append(self, bar: Bar, *, now: datetime | None = None) -> bool:
        """Append one closed bar. Returns True when it was stored."""

        if bar.symbol != self.symbol or bar.timeframe != self.timeframe:
            raise DataIntegrityError(
                f"bar {bar.symbol} {bar.timeframe} does not belong to "
                f"{self.symbol} {self.timeframe}"
            )
        if now is not None and bar.close_time > now:
            raise DataIntegrityError(
                f"{self.symbol} {self.timeframe}: refusing forming bar at "
                f"{bar.open_time.isoformat()} (close_time {bar.close_time.isoformat()} > "
                f"now {now.isoformat()})"
            )

        last = self.last
        if last is not None:
            if bar.open_time == last.open_time:
                if self.duplicate_policy == "drop":
                    return False
                raise DataIntegrityError(
                    f"{self.symbol} {self.timeframe}: duplicate bar at "
                    f"{bar.open_time.isoformat()}"
                )
            if bar.open_time < last.open_time:
                raise DataIntegrityError(
                    f"{self.symbol} {self.timeframe}: bar {bar.open_time.isoformat()} is "
                    f"older than the last bar {last.open_time.isoformat()}"
                )
            expected = last.open_time + self._step
            if self.reject_gaps and bar.open_time != expected:
                raise DataIntegrityError(
                    f"{self.symbol} {self.timeframe}: missing bar between "
                    f"{last.open_time.isoformat()} and {bar.open_time.isoformat()}"
                )

        self._bars.append(bar)
        return True

    def extend(self, bars, *, now: datetime | None = None) -> int:
        """Append many bars in order. Returns the number stored."""

        stored = 0
        for bar in bars:
            if self.append(bar, now=now):
                stored += 1
        return stored

    # -- reading -----------------------------------------------------------

    @property
    def bars(self) -> tuple[Bar, ...]:
        return tuple(self._bars)

    @property
    def last(self) -> Bar | None:
        return self._bars[-1] if self._bars else None

    def window(self, count: int) -> tuple[Bar, ...]:
        if count <= 0:
            return ()
        items = list(self._bars)
        return tuple(items[-count:])

    def __len__(self) -> int:
        return len(self._bars)

    def __iter__(self):
        return iter(self._bars)

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return (
            f"BarStore(symbol={self.symbol!r}, timeframe={self.timeframe!r}, "
            f"bars={len(self._bars)})"
        )
