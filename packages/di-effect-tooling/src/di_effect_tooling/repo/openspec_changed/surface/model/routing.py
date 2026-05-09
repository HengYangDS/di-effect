"""Changed-scope OpenSpec routing aggregate."""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.openspec_change.routing.entries.model import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change.routing.findings.model import OpenSpecRoutingFinding
from di_effect_tooling.repo.openspec_change.routing.surface import OpenSpecChangeRoutingSurface
from di_effect_tooling.repo.openspec_changed.surface.aggregation import flatten_values

# ============================================================================
# Public API
# ============================================================================


@frozen
class OpenSpecChangedRoutingSurfaceAggregate:
    """Aggregated changed-scope routing surface view."""

    routing_surfaces: Tuple[OpenSpecChangeRoutingSurface, ...] = ()

    @property
    def entries(self) -> Tuple[ChangeRoutingEntry, ...]:
        """Return flattened routing entries."""
        return flatten_values(surface.entries for surface in self.routing_surfaces)

    @property
    def governance_findings(self) -> Tuple[OpenSpecRoutingFinding, ...]:
        """Return flattened gate-grade routing governance findings."""
        return flatten_values(surface.governance_findings for surface in self.routing_surfaces)

    @property
    def findings(self) -> Tuple[OpenSpecRoutingFinding, ...]:
        """Return flattened routing diagnostics."""
        return flatten_values(surface.findings for surface in self.routing_surfaces)
