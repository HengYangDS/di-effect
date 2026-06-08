"""Governance runtime effect environment.

Responsibility: Bind repo governance programs to core Clock, EventBus, and evidence capabilities.
Usage: Construct an environment at CLI or test boundaries and pass it to core Effect programs.
Boundary: No policy evaluation, filesystem IO, command execution, or rendering.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol

from di_effect_core.events.bus.protocol import EventBus
from di_effect_core.result.base import Result
from di_effect_core.runtime.clock.protocol import Clock

# ============================================================================
# Public API
# ============================================================================


class EvidenceSink(Protocol):
    """Injected governance evidence publication capability."""

    def record(self, payload: Mapping[str, object]) -> Result[Exception, Mapping[str, object]]:
        """Record one evidence payload and return the accepted payload."""
        ...


@dataclass(frozen=True)
class GovernanceRuntimeEnv:
    """Injected capabilities for one governance policy effect program."""

    clock: Clock
    event_bus: EventBus
    evidence_sink: EvidenceSink
