"""OpenSpec routing finding model helpers.

Responsibility: define normalized routing finding values and stable rendering helpers.
Usage: import from routing surfaces, changed aggregates, and governance reporting.
Boundary: finding model and text rendering only; entry-to-finding projection stays in a sibling module.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

OPENSPEC_ROUTING_FINDING_ERROR = 'error'
OPENSPEC_ROUTING_FINDING_WARNING = 'warning'
OPENSPEC_ROUTING_FINDING_RESOLUTION = 'resolution'
OPENSPEC_ROUTING_FINDING_FACET = 'facet'
OPENSPEC_ROUTING_FINDING_GOVERNANCE = 'governance'

# ============================================================================
# Public API
# ============================================================================


@frozen
class OpenSpecRoutingFinding:
    """One normalized routing finding derived from proposal routing metadata."""

    proposal_path: str
    change_name: str
    state: str
    capability: str
    normalized_capability: str
    severity: str
    category: str
    code: str
    message: str

    @property
    def is_blocking(self) -> bool:
        """Return whether this routing finding is blocking."""
        return self.severity == OPENSPEC_ROUTING_FINDING_ERROR

    @property
    def text(self) -> str:
        """Return one stable human-oriented finding line."""
        return f'{self.proposal_path}: {self.message}'


def render_routing_findings(
    findings: Sequence[OpenSpecRoutingFinding],
) -> Tuple[str, ...]:
    """Return stable text lines for routing findings."""
    return tuple(finding.text for finding in findings)
