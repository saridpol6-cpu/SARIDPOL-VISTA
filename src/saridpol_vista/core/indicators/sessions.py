"""Session lookup in the project timezone (formula spec section 4).

Two session styles exist (audit F-01):

- **Exchange session** — weekdays plus a start/end time. A moment outside the
  window has no session key, exactly as before.
- **Continuous session** (crypto 24/7) — every weekday, no closed window. The
  key changes once per day at ``reset_time`` in the session ``timezone``, so
  weekends stay inside one running VWAP instead of producing a gap.

Both styles return ``(session_name, session_start_date)`` so one key lasts for
the whole session, including across midnight.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime, timedelta, time, tzinfo

from ...errors import ConfigError
from ...timeutil import resolve_timezone
from ..types import SessionLike


def _day_in_range(weekday: int, day_from: int, day_to: int) -> bool:
    if day_from <= day_to:
        return day_from <= weekday <= day_to
    return weekday >= day_from or weekday <= day_to


def session_timezone(session: SessionLike, fallback: tzinfo) -> tzinfo:
    """Timezone declared by the session, or the project timezone."""

    name = getattr(session, "timezone", "") or ""
    if not name:
        return fallback
    try:
        return resolve_timezone(name)
    except ConfigError:  # the symbol loader validates the name first
        return fallback


def _continuous_key(moment: datetime, session: SessionLike) -> tuple[str, date]:
    reset: time = getattr(session, "reset_time", None) or time(0, 0)
    local = moment
    local_time = local.timetz().replace(tzinfo=None)
    day = local.date()
    if reset > time(0, 0) and local_time < reset:
        day -= timedelta(days=1)
    return (session.name, day)


def session_key(
    moment: datetime,
    sessions: Sequence[SessionLike],
    tz: tzinfo,
) -> tuple[str, date] | None:
    """Return ``(session_name, session_start_date)`` for a UTC moment.

    ``session_start_date`` is the local date on which the session began, so an
    overnight session keeps one key across midnight. Returns None when the
    moment is outside every configured session.
    """

    if moment.tzinfo is None:
        raise ValueError("moment must be timezone-aware")

    for session in sessions:
        if getattr(session, "continuous", False):
            return _continuous_key(moment.astimezone(session_timezone(session, tz)), session)

    local = moment.astimezone(tz)
    weekday = local.isoweekday()
    local_time = local.timetz().replace(tzinfo=None)
    local_date = local.date()

    for session in sessions:
        start: time = session.start  # type: ignore[assignment]
        end: time = session.end  # type: ignore[assignment]

        if start <= end:
            if not _day_in_range(weekday, session.day_from, session.day_to):
                continue
            if start <= local_time <= end:
                return (session.name, local_date)
            continue

        # Overnight session, for example 22:00 -> 02:00.
        if local_time >= start:
            if not _day_in_range(weekday, session.day_from, session.day_to):
                continue
            return (session.name, local_date)
        if local_time <= end:
            previous_weekday = 7 if weekday == 1 else weekday - 1
            if not _day_in_range(previous_weekday, session.day_from, session.day_to):
                continue
            return (session.name, local_date - timedelta(days=1))

    return None
