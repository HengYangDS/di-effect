"""Tests for di_effect_tooling.workflow.execution.primitives.parallel."""

# ============================================================================
# Imports
# ============================================================================

import time

import di_effect_tooling.workflow.execution.primitives.parallel as module

# ============================================================================
# Tests
# ============================================================================


def test_map_ordered_tasks_preserves_input_order_with_parallel_workers() -> None:
    def _runner(value: int) -> int:
        time.sleep(0.01 * (3 - value))
        return value

    assert module.map_ordered_tasks([1, 2, 3], runner=_runner, workers=3) == [1, 2, 3]


def test_map_ordered_tasks_runs_serially_when_worker_count_is_one() -> None:
    observed = []

    def _runner(value: str) -> str:
        observed.append(value)
        return value.upper()

    assert module.map_ordered_tasks(['a', 'b'], runner=_runner, workers=1) == ['A', 'B']
    assert observed == ['a', 'b']
