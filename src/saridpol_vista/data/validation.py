"""Sequence-level bar validation (test plan T01)."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import timedelta

from ..errors import DataIntegrityError
from .models import Bar, timeframe_minutes


def check_sequence(
    bars: Iterable[Bar],
    *,
    reject_gaps: bool = True,
) -> tuple[Bar, ...]:
    """Validate and order a bar sequence.

    Rules:
    - every bar is valid on its own (``Bar`` validates OHLC and times);
    - all bars share one symbol and one timeframe;
    - a duplicate open_time is rejected;
    - with ``reject_gaps`` an unexpected distance between open_time values is
      rejected; sessions and weekends are not modelled here, so callers that
      need session gaps pass ``reject_gaps=False``.
    - the returned tuple is ordered by open_time.

    A warming-up series may start anywhere. Only the distance *between* bars is
    checked, never the distance before the first bar.
    """

    ordered = sorted(bars, key=lambda bar: bar.open_time)
    if not ordered:
        return ()

    symbol = ordered[0].symbol
    timeframe = ordered[0].timeframe
    step = timedelta(minutes=timeframe_minutes(timeframe))

    previous: Bar | None = None
    for bar in ordered:
        if bar.symbol != symbol:
            raise DataIntegrityError(
                f"mixed symbols in one series: {symbol!r} and {bar.symbol!r}"
            )
        if bar.timeframe != timeframe:
            raise DataIntegrityError(
                f"mixed timeframes in one series: {timeframe!r} and {bar.timeframe!r}"
            )
        if previous is not None:
            expected = previous.open_time + step
            if bar.open_time == previous.open_time:
                raise DataIntegrityError(
                    f"{symbol} {timeframe}: duplicate bar at {bar.open_time.isoformat()}"
                )
            if reject_gaps and bar.open_time != expected:
                raise DataIntegrityError(
                    f"{symbol} {timeframe}: missing bar between "
                    f"{previous.open_time.isoformat()} and {bar.open_time.isoformat()} "
                    f"(expected open at {expected.isoformat()})"
                )
        previous = bar

    return tuple(ordered)


def require_closed(bar: Bar, now) -> None:
    """Reject a bar that is not closed at ``now``."""

    if bar.close_time > now:
        raise DataIntegrityError(
            f"{bar.symbol} {bar.timeframe}: bar is not closed at {now.isoformat()} "
            f"(close_time {bar.close_time.isoformat()})"
        )


def bars_are_continuous(bars: Sequence[Bar]) -> bool:
    """True when every neighbour is exactly one timeframe apart."""

    if len(bars) < 2:
        return True
    step = timedelta(minutes=timeframe_minutes(bars[0].timeframe))
    return all(b.open_time - a.open_time == step for a, b in zip(bars, bars[1:]))
