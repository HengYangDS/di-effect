"""Governance-kernel outcome contracts.

Responsibility: define governed transition outcomes ready for Chronicle projection.
Usage: import from runtime surfaces that publish or persist completed governance plan outcomes.
Boundary: outcome construction only; no planning, proof execution, IO, or Chronicle writing.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_compat.runtime.map_backend import map_backend

from .plans import GovernancePlan

# ============================================================================
# Public API
# ============================================================================


@frozen
class GovernanceOutcome:
    """Governed transition outcome ready for Chronicle projection."""

    plan: GovernancePlan
    status: str
    chronicle_event: MapBackend[str, object] = field(factory=map_backend, converter=map_backend)
    notes: str = ''
    metadata: MapBackend[str, object] = field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize outcome text fields."""
        object.__setattr__(self, 'status', str(self.status or '').strip().lower())
        object.__setattr__(self, 'notes', str(self.notes or '').strip())


def build_governance_outcome(
    plan: GovernancePlan,
    *,
    status: str,
    chronicle_event: Optional[Mapping[str, object]] = None,
    notes: str = '',
    metadata: Optional[Mapping[str, object]] = None,
) -> GovernanceOutcome:
    """Build a normalized governed transition outcome."""
    return GovernanceOutcome(
        plan=plan,
        status=status,
        chronicle_event=chronicle_event or {},
        notes=notes,
        metadata=metadata or {},
    )
