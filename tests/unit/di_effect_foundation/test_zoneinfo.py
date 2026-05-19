"""Tests for zoneinfo foundation helpers."""

# ============================================================================
# Imports
# ============================================================================

import zoneinfo

import di_effect_foundation.stdlib.zoneinfo as zoneinfo_module

# ============================================================================
# Tests
# ============================================================================


def test_zoneinfo_exports_stdlib_surface() -> None:
    assert zoneinfo_module.ZoneInfo is zoneinfo.ZoneInfo
    assert zoneinfo_module.available_timezones is zoneinfo.available_timezones
