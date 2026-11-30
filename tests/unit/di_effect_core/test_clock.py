"""Tests for runtime clock contracts."""

# ============================================================================
# Imports
# ============================================================================

from datetime import UTC
from datetime import datetime

from di_effect_core.runtime.clock.frozen import FrozenClock
from di_effect_core.runtime.clock.system import system_clock

# ============================================================================
# Tests
# ============================================================================


def test_frozen_clock_returns_deterministic_wall_and_monotonic_time() -> None:
    clock = FrozenClock(wall_time=1_700_000_000.25, monotonic_time=12.5)

    assert clock.timestamp() == 1_700_000_000.25
    assert clock.monotonic() == 12.5
    assert clock.utc_now() == datetime.fromtimestamp(1_700_000_000.25, UTC)


def test_system_clock_returns_runtime_time() -> None:
    clock = system_clock()

    before = clock.timestamp()
    now = clock.utc_now().timestamp()
    after = clock.timestamp()

    # `datetime` drops the part below a microsecond, and a float timestamp of today resolves about
    # a quarter of one, so the three readings are ordered within two microseconds.
    assert before - 2e-6 <= now <= after + 2e-6
    assert clock.monotonic() <= clock.monotonic()
