"""Temporal schedule payload plan model."""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_compat.runtime.attrs import frozen
from di_effect_orchestration.workers.temporal.scheduling.payloads.identity import ScheduleIdentity
from di_effect_orchestration.workers.temporal.scheduling.payloads.identity import ScheduleRoute
from di_effect_orchestration.workers.temporal.scheduling.payloads.timing import ScheduleCadence
from di_effect_orchestration.workers.temporal.scheduling.payloads.timing import ScheduleTimeouts

# ============================================================================
# Public API
# ============================================================================


@frozen
class SchedulePayloadPlan:
    """Resolved schedule plan rendered into payload, memo, and Temporal UI metadata."""

    identity: ScheduleIdentity
    route: ScheduleRoute
    cadence: ScheduleCadence
    timeouts: ScheduleTimeouts
    command: object
    job_metadata: Mapping[str, object]
    trigger_policy: Mapping[str, object]
    temporal_contract: Mapping[str, object]
    invocation_context: Optional[Mapping[str, object]]
