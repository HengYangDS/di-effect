"""Tests for di_effect_tooling.workflow.coercion."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone

from di_effect_tooling.workflow.coercion import clamp_float
from di_effect_tooling.workflow.coercion import parse_float
from di_effect_tooling.workflow.coercion import parse_float_or_default
from di_effect_tooling.workflow.coercion import parse_int
from di_effect_tooling.workflow.coercion import parse_int_or_default
from di_effect_tooling.workflow.coercion import parse_utc_timestamp

# ============================================================================
# Tests
# ============================================================================


def test_parse_utc_timestamp_normalizes_zulu_timestamp() -> None:
    assert parse_utc_timestamp('2099-01-02T03:04:05Z') == datetime(
        2099,
        1,
        2,
        3,
        4,
        5,
        tzinfo=timezone.utc,
    )


def test_parse_float_and_int_helpers_handle_invalid_values() -> None:
    assert parse_float('3.25') == 3.25
    assert parse_float(object()) is None
    assert parse_int('7') == 7
    assert parse_int('bad') is None


def test_parse_default_helpers_and_clamp_float_apply_fallbacks() -> None:
    assert parse_float_or_default('bad', default=1.5) == 1.5
    assert parse_int_or_default('bad', default=2) == 2
    assert clamp_float(5.0, 0.0, 3.0) == 3.0
