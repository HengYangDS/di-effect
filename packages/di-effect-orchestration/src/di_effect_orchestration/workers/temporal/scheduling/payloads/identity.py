"""Temporal schedule identity and route models."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class ScheduleIdentity:
    """Stable Temporal identity for one managed schedule."""

    job_name: str
    schedule_id: str
    workflow_name: str
    workflow_id: str


@frozen
class ScheduleRoute:
    """Temporal routing and repo execution lane facts for one schedule."""

    namespace: str
    task_queue: str
    profile: str
    cycle_stage: str
    verify_mode: str
    cycle_executor_mode: str
