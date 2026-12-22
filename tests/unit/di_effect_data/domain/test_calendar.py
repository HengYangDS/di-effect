"""Tests for the trading calendar and session records."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.domain.calendar import Session
from di_effect_data.domain.calendar import TradingCalendar

# ============================================================================
# Tests
# ============================================================================


def test_calendar_answers_trading_days_and_sessions() -> None:
    calendar = TradingCalendar(
        market="XSHG",
        timezone="Asia/Shanghai",
        trading_days=("2026-01-02", "2026-01-05"),
        sessions=(Session(open="09:30", close="15:00"),),
    )

    assert calendar.is_trading_day("2026-01-02")
    assert not calendar.is_trading_day("2026-01-03")
    assert calendar.sessions_for("2026-01-05") == (Session(open="09:30", close="15:00"),)
    assert calendar.sessions_for("2026-01-03") == ()


def test_calendar_refuses_an_unknown_timezone_or_bad_session() -> None:
    with pytest.raises(ValueError, match="timezone"):
        TradingCalendar(market="XSHG", timezone="Mars/Olympus", trading_days=("2026-01-02",))
    with pytest.raises(ValueError, match="close"):
        Session(open="15:00", close="09:30")
    with pytest.raises(ValueError, match="ascending"):
        TradingCalendar(
            market="XSHG",
            timezone="Asia/Shanghai",
            trading_days=("2026-01-05", "2026-01-02"),
        )
    with pytest.raises(ValueError, match="ISO date"):
        TradingCalendar(market="XSHG", timezone="Asia/Shanghai", trading_days=("02-01-2026",))


def test_calendar_refuses_an_empty_timezone() -> None:
    with pytest.raises(ValueError, match="unknown timezone"):
        TradingCalendar(market="XSHG", timezone="", trading_days=("2026-01-02",))
