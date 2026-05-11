"""Core data models for agent coordination and telemetry.

Responsibility: define the standardized Pulse and TelemetryEvent models.
Usage: import from core coordination or telemetry flows.
Boundary: data models only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

import di_effect_compat.runtime.attrs as attrs

# ============================================================================
# Public API
# ============================================================================



@attrs.frozen(slots=True)
class AgentPulse:
    """Standardized agent heartbeat (Pulse)."""

    agent_id: str
    pid: int
    stage: str
    timestamp: int
    subject_ids: List[str] = attrs.field(factory=list)
    metadata: Dict[str, object] = attrs.field(factory=dict)


@attrs.frozen(slots=True)
class TelemetryEvent:
    """Structured telemetry event for autopilot observability."""

    agent_id: str
    timestamp: int
    level: str
    category: str
    message: str
    metadata: Dict[str, object] = attrs.field(factory=dict)
