"""Tests for backfill helpers."""

import pytest

from di_effect_data.backfill import parse_backfill_window
from di_effect_data.backfill import parse_event_window
from di_effect_data.backfill import split_backfill_window


def test_parse_backfill_window():
    start, end = parse_backfill_window('2026-01-01/2026-01-02')
    assert start.strftime('%Y-%m-%d') == '2026-01-01'
    assert end.strftime('%Y-%m-%d') == '2026-01-02'


def test_parse_event_window_hours():
    duration = parse_event_window('PT6H')
    assert duration.total_seconds() == 6 * 3600


def test_split_backfill_window_day():
    windows = split_backfill_window('2026-01-01/2026-01-03', granularity='day')
    assert len(windows) == 2
    assert windows[0][0].startswith('2026-01-01')
    assert windows[1][0].startswith('2026-01-02')


def test_split_backfill_window_invalid():
    with pytest.raises(ValueError):
        split_backfill_window('2026-01-01/2026-01-01', granularity='day')
