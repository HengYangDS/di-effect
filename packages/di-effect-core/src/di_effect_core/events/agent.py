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

import di_effect_compat.attrs as attrs  # noqa: PLR0402

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AgentPulse',
    'TelemetryEvent',
]

# ============================================================================
# Models
# ============================================================================


@attrs.frozen(slots=True)
class AgentPulse:
    """Standardized agent heartbeat (Pulse).

    Attributes:
        agent_id (str): Unique identity of the agent.
        pid (int): Process ID of the agent session.
        stage (str): Current governance stage.
        timestamp (int): Unix timestamp of the heartbeat.
        claim_ids (List[str]): IDs of the tasks currently claimed by this agent.
        metadata (Dict[str, object]): Supplemental heartbeat metadata.
    """

    agent_id: str
    pid: int
    stage: str
    timestamp: int
    claim_ids: List[str] = attrs.field(factory=list)
    metadata: Dict[str, object] = attrs.field(factory=dict)


@attrs.frozen(slots=True)
class TelemetryEvent:
    """Structured telemetry event for autopilot observability.

    Attributes:
        agent_id (str): Unique identity of the agent.
        timestamp (int): Unix timestamp of the event.
        level (str): Event severity level (e.g., 'INFO', 'WARN', 'ERROR').
        category (str): Event category (e.g., 'plan', 'tool', 'coordination').
        message (str): Human-readable event message.
        metadata (Dict[str, object]): Structured event payload.
    """

    agent_id: str
    timestamp: int
    level: str
    category: str
    message: str
    metadata: Dict[str, object] = attrs.field(factory=dict)
