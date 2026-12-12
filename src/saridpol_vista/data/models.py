"""Immutable market data models.

Contracts follow docs/engine-interfaces.md section 0. Fields are frozen: an
engine can never change market data.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, time
from math import isfinite

from ..errors import DataIntegrityError

TIMEFRAME_MINUTES: dict[str, int] = {
    "M1": 1,
    "M5": 5,
    "M15": 15,
    "M30": 30,
    "H1": 60,
    "H4": 240,
    "D1": 1440,
    "W1": 10080,
}


def timeframe_minutes(timeframe: str) -> int:
    try:
        return TIMEFRAME_MINUTES[timeframe]
    except KeyError as exc:
        raise DataIntegrityError(f"unknown timeframe: {timeframe!r}") from exc


def _require_aware(value: datetime, field_name: str) -> None:
    if not isinstance(value, datetime):
        raise DataIntegrityError(f"{field_name} must be a datetime, got {type(value).__name__}")
    if value.tzinfo is None or value.utcoffset() is None:
        raise DataIntegrityError(f"{field_name} must be timezone-aware (UTC): {value!r}")


@dataclass(frozen=True)
class Session:
    """A trading session. day 1 = Monday, 7 = Sunday.

    An exchange session is defined by weekdays and a start/end time. A
    ``continuous`` session (crypto 24/7) has no closed window: it covers every
    weekday and resets once per day at ``reset_time`` in ``timezone`` (audit
    F-01). ``timezone`` is an IANA name such as ``UTC``; when it is empty the
    project timezone is used, as before for exchange sessions.
    """

    name: str
    day_from: int
    day_to: int
    start: time
    end: time
    continuous: bool = False
    reset_time: time = time(0, 0)
    timezone: str = ""

    def __post_init__(self) -> None:
        if not self.name:
            raise DataIntegrityError("session name is required")
        if not (1 <= self.day_from <= 7 and 1 <= self.day_to <= 7):
            raise DataIntegrityError(f"session {self.name}: day must be 1..7")
        if not (isinstance(self.start, time) and isinstance(self.end, time)):
            raise DataIntegrityError(f"session {self.name}: start and end must be time values")
        if self.continuous:
            if (self.day_from, self.day_to) != (1, 7):
                raise DataIntegrityError(
                    f"session {self.name}: a continuous session must cover every day (1..7)"
                )
            if not isinstance(self.reset_time, time):
                raise DataIntegrityError(
                    f"session {self.name}: reset_time must be a time value"
                )
        if self.timezone:
            from ..timeutil import resolve_timezone

            resolve_timezone(self.timezone)


@dataclass(frozen=True)
class Bar:
    """One closed bar. A forming bar is never stored (see store/bar_store.py)."""

    symbol: str
    timeframe: str
    open_time: datetime
    close_time: datetime
    available_time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float

    def __post_init__(self) -> None:
        if not isinstance(self.symbol, str) or not self.symbol.strip():
            raise DataIntegrityError("bar.symbol must be a non-empty string")
        timeframe_minutes(self.timeframe)
        _require_aware(self.open_time, "open_time")
        _require_aware(self.close_time, "close_time")
        _require_aware(self.available_time, "available_time")

        if self.close_time <= self.open_time:
            raise DataIntegrityError(
                f"{self.symbol} {self.timeframe}: close_time must be after open_time "
                f"({self.open_time.isoformat()} -> {self.close_time.isoformat()})"
            )
        if self.available_time < self.close_time:
            raise DataIntegrityError(
                f"{self.symbol} {self.timeframe}: available_time "
                f"{self.available_time.isoformat()} is before close_time "
                f"{self.close_time.isoformat()}"
            )

        prices = {
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
        }
        for name, value in prices.items():
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not isfinite(value):
                raise DataIntegrityError(
                    f"{self.symbol} {self.timeframe}: {name} must be a finite number"
                )

        if self.high < self.low:
            raise DataIntegrityError(
                f"{self.symbol} {self.timeframe}: high {self.high} is below low {self.low}"
            )
        if not (self.low <= self.open <= self.high):
            raise DataIntegrityError(
                f"{self.symbol} {self.timeframe}: open {self.open} is outside "
                f"[{self.low}, {self.high}]"
            )
        if not (self.low <= self.close <= self.high):
            raise DataIntegrityError(
                f"{self.symbol} {self.timeframe}: close {self.close} is outside "
                f"[{self.low}, {self.high}]"
            )
        if not isinstance(self.volume, (int, float)) or isinstance(self.volume, bool):
            raise DataIntegrityError(f"{self.symbol} {self.timeframe}: volume must be a number")
        if not isfinite(self.volume) or self.volume < 0:
            raise DataIntegrityError(
                f"{self.symbol} {self.timeframe}: volume must be finite and >= 0"
            )


@dataclass(frozen=True)
class SymbolSpec:
    """Instrument specification. Values come from configuration, never from code."""

    symbol: str
    aliases: tuple[str, ...]
    contract_size: float
    tick_size: float
    tick_value: float
    volume_step: float
    volume_min: float
    volume_max: float
    sessions: tuple[Session, ...]
    currency: str

    def __post_init__(self) -> None:
        if not self.symbol:
            raise DataIntegrityError("symbol spec needs a symbol name")
        if self.tick_size <= 0:
            raise DataIntegrityError(f"{self.symbol}: tick_size must be > 0")
        if self.contract_size <= 0:
            raise DataIntegrityError(f"{self.symbol}: contract_size must be > 0")
        if self.volume_step <= 0:
            raise DataIntegrityError(f"{self.symbol}: volume_step must be > 0")
        if self.volume_min > self.volume_max:
            raise DataIntegrityError(f"{self.symbol}: volume_min is above volume_max")

    @property
    def value_per_price_unit(self) -> float:
        """Money value of one price unit for one lot (formula spec section 12)."""

        return self.tick_value / self.tick_size * self.contract_size
