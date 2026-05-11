"""Tests for backfill helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_data.runtime.windows import parse_backfill_window
from di_effect_data.runtime.windows import parse_event_window
from di_effect_data.runtime.windows import split_backfill_window

# ============================================================================
# Tests
# ============================================================================


def test_parse_backfill_window() -> None:
    start, end = parse_backfill_window('2026-01-01/2026-01-02')
    assert start.strftime('%Y-%m-%d') == '2026-01-01'
    assert end.strftime('%Y-%m-%d') == '2026-01-02'


def test_parse_backfill_window_invalid_inputs() -> None:
    with pytest.raises(ValueError):
        parse_backfill_window('')
    with pytest.raises(ValueError):
        parse_backfill_window('2026-01-01')
    with pytest.raises(ValueError):
        parse_backfill_window('2026-01-02/2026-01-01')


def test_parse_event_window_hours() -> None:
    duration = parse_event_window('PT6H')
    assert duration.total_seconds() == 6 * 3600


def test_parse_event_window_days_minutes_seconds() -> None:
    duration = parse_event_window('P1DT2H3M4S')
    assert duration.total_seconds() == 1 * 86400 + 2 * 3600 + 3 * 60 + 4


def test_parse_event_window_invalid() -> None:
    with pytest.raises(ValueError):
        parse_event_window('')
    with pytest.raises(ValueError):
        parse_event_window('PX1H')


def test_split_backfill_window_day() -> None:
    windows = split_backfill_window('2026-01-01/2026-01-03', granularity='day')
    assert len(windows) == 2
    assert windows[0][0].startswith('2026-01-01')
    assert windows[1][0].startswith('2026-01-02')


def test_split_backfill_window_hour_week_month() -> None:
    hour_windows = split_backfill_window(
        '2026-01-01T00:00:00/2026-01-01T02:00:00', granularity='hour'
    )
    assert len(hour_windows) == 2
    week_windows = split_backfill_window('2026-01-01/2026-01-15', granularity='week')
    assert len(week_windows) == 2
    month_windows = split_backfill_window('2026-01-31/2026-03-01', granularity='month')
    assert month_windows[0][1].startswith('2026-02-28')


def test_split_backfill_window_max_runs_and_unsupported() -> None:
    windows = split_backfill_window('2026-01-01/2026-01-05', granularity='day', max_runs=1)
    assert len(windows) == 1
    with pytest.raises(ValueError):
        split_backfill_window('2026-01-01/2026-01-02', granularity='year')


def test_split_backfill_window_invalid() -> None:
    with pytest.raises(ValueError):
        split_backfill_window('2026-01-01/2026-01-01', granularity='day')
