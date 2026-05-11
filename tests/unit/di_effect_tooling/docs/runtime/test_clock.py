"""Tests for DocOS UTC clock runtime helpers."""

# ============================================================================
# Imports
# ============================================================================

from datetime import date

from di_effect_tooling.docs.docos.runtime.clock import utc_now_timestamp
from di_effect_tooling.docs.docos.runtime.clock import utc_today
from di_effect_tooling.docs.docos.runtime.clock import utc_today_iso

# ============================================================================
# Tests
# ============================================================================


def test_utc_today_returns_date() -> None:
    assert isinstance(utc_today(), date)


def test_utc_today_iso_format() -> None:
    iso_date = utc_today_iso()

    assert len(iso_date) == 10
    assert iso_date[4] == '-'


def test_utc_now_timestamp_is_iso_like() -> None:
    timestamp = utc_now_timestamp()

    assert 'T' in timestamp
