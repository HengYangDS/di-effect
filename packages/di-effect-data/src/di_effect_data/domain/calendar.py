"""Trading calendar and session reference records.

Responsibility: Model a market's trading days, sessions and timezone with validation.
Usage: Use when a dataset fact needs to know whether a day trades and which sessions it has.
Boundary: In-memory calendar records only; no exchange feed or holiday provider.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from datetime import time
from zoneinfo import ZoneInfo
from zoneinfo import ZoneInfoNotFoundError

from attrs import field
from attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================


@frozen
class Session:
    """One trading session in local market time."""

    open: str
    close: str

    def __attrs_post_init__(self) -> None:
        """Validate the session times."""
        opening = _parse_clock("open", self.open)
        closing = _parse_clock("close", self.close)
        if closing <= opening:
            raise ValueError("session close must be after open")


@frozen
class TradingCalendar:
    """Trading days, sessions and timezone of one market."""

    market: str
    timezone: str
    trading_days: tuple[str, ...]
    sessions: tuple[Session, ...] = field(factory=tuple)

    def __attrs_post_init__(self) -> None:
        """Validate the market, timezone and trading days."""
        if not self.market.strip():
            raise ValueError("calendar market must be non-empty text")
        _zone(self.timezone)
        days = [_parse_day(day) for day in self.trading_days]
        if days != sorted(set(days)):
            raise ValueError("calendar trading_days must be unique and ascending")

    def is_trading_day(self, day: str) -> bool:
        """Return True when the day is one of the calendar's trading days."""
        return _parse_day(day) in {_parse_day(item) for item in self.trading_days}

    def sessions_for(self, day: str) -> tuple[Session, ...]:
        """Return the day's sessions, empty on a non-trading day."""
        return self.sessions if self.is_trading_day(day) else ()


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_day(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"calendar day must be an ISO date, not {value!r}") from exc


def _parse_clock(name: str, value: str) -> time:
    try:
        return time.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"session {name} must be HH:MM, not {value!r}") from exc


def _zone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError(f"unknown timezone: {name!r}") from exc
