"""Temporal schedule cadence and timeout models."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class ScheduleCadence:
    """Cadence and overlap facts for one Temporal schedule."""

    every_minutes: int
    overlap_policy: str


@frozen
class ScheduleTimeouts:
    """Workflow and activity timeout facts for one Temporal schedule."""

    activity_timeout_seconds: int
    workflow_execution_timeout_seconds: int
    run_timeout_seconds: int
    task_timeout_seconds: int
