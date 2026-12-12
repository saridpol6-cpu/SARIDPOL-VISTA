"""Timezone helpers. All times inside the system are UTC-aware datetimes."""

from __future__ import annotations

from datetime import timedelta, timezone, tzinfo

from .errors import ConfigError

# Fallback offsets for Windows machines without the IANA tz database.
_FIXED_OFFSETS = {
    "Asia/Bangkok": 7,
    "UTC": 0,
    "Etc/UTC": 0,
}


def resolve_timezone(name: str) -> tzinfo:
    """Return a tzinfo for a project timezone name.

    Asia/Bangkok has no daylight saving time, so a fixed +07:00 offset is
    identical to the IANA rule. Using the fixed offset keeps the result
    deterministic on machines without tzdata.
    """

    if not isinstance(name, str) or not name.strip():
        raise ConfigError("timezone must be a non-empty string")

    if name in _FIXED_OFFSETS:
        return timezone(timedelta(hours=_FIXED_OFFSETS[name]), name)

    try:
        from zoneinfo import ZoneInfo

        return ZoneInfo(name)
    except Exception as exc:  # noqa: BLE001 - any zoneinfo failure is a config error
        raise ConfigError(f"unknown timezone: {name!r}") from exc
