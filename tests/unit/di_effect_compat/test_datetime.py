"""Tests for di_effect_compat.datetime."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from datetime import datetime
from datetime import timedelta
from datetime import timezone

import pytest

from di_effect_compat.datetime import date_fromisoformat
from di_effect_compat.datetime import datetime_fromisoformat
from di_effect_compat.datetime import parse_isoformat

# ============================================================================
# Tests
# ============================================================================


def test_date_fromisoformat_parses_basic_date():
    assert date_fromisoformat('2026-03-26') == date(2026, 3, 26)


def test_datetime_fromisoformat_parses_z_suffix():
    parsed = datetime_fromisoformat('2026-03-26T12:34:56Z')
    assert parsed == datetime(2026, 3, 26, 12, 34, 56, tzinfo=timezone.utc)


def test_datetime_fromisoformat_parses_compact_offset():
    parsed = datetime_fromisoformat('2026-03-26T12:34:56+0130')
    assert parsed.utcoffset() == timedelta(hours=1, minutes=30)


def test_parse_isoformat_returns_date_for_date_input():
    parsed = parse_isoformat('2026-03-26')
    assert parsed == date(2026, 3, 26)


def test_datetime_fromisoformat_coerces_date_input_to_midnight():
    parsed = datetime_fromisoformat('2026-03-26')
    assert parsed == datetime(2026, 3, 26, 0, 0, 0)


def test_iso_helpers_reject_invalid_value():
    with pytest.raises(ValueError):
        date_fromisoformat('bad-date')
    with pytest.raises(ValueError):
        datetime_fromisoformat('bad-date')
