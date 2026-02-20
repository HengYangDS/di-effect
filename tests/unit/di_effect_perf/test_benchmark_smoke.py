"""Smoke benchmark to ensure pytest-benchmark output is generated."""

# ============================================================================
# Imports
# ============================================================================

import pytest

# ============================================================================
# Helpers
# ============================================================================

EXPECTED_SUM = 499500


def _sum_range() -> int:
    """Sum range."""
    total = 0
    for value in range(1000):
        total += value
    return total


# ============================================================================
# Tests
# ============================================================================


@pytest.mark.benchmark
def test_benchmark_smoke(benchmark) -> None:
    result = benchmark(_sum_range)
    assert result == EXPECTED_SUM
