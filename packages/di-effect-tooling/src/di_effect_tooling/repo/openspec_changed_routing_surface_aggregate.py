"""Shared OpenSpec changed-routing aggregate helpers.

Responsibility: Combine routing surfaces referenced by a changed OpenSpec scope into one SSOT view.
Usage: Import from changed-surface and spec-delta policy flows needing one routing aggregate.
Boundary: Pure value aggregation over precomputed routing surfaces only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Sequence
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.openspec_change_aggregate import OpenSpecChangeAggregate
from di_effect_tooling.repo.openspec_change_routing import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change_routing_surface import OpenSpecChangeRoutingSurface
from di_effect_tooling.repo.openspec_routing_findings import OpenSpecRoutingFinding

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OpenSpecChangedRoutingSurfaceAggregate',
    'build_changed_routing_surface_aggregate',
]

# ============================================================================
# Types and Constants
# ============================================================================


@frozen
class OpenSpecChangedRoutingSurfaceAggregate:
    """Aggregated changed-scope routing surface view.

    Attributes:
        routing_surfaces (Tuple[OpenSpecChangeRoutingSurface, ...]): Routing surfaces referenced by
            the changed scope.
    """

    routing_surfaces: Tuple[OpenSpecChangeRoutingSurface, ...] = ()

    @property
    def entries(self) -> Tuple[ChangeRoutingEntry, ...]:
        """Return flattened routing entries.

        Returns:
            Tuple[ChangeRoutingEntry, ...]: Computed result.
        """
        entries = []
        for surface in self.routing_surfaces:
            entries.extend(surface.entries)
        return tuple(entries)

    @property
    def governance_findings(self) -> Tuple[OpenSpecRoutingFinding, ...]:
        """Return flattened gate-grade routing governance findings.

        Returns:
            Tuple[OpenSpecRoutingFinding, ...]: Computed result.
        """
        findings = []
        for surface in self.routing_surfaces:
            findings.extend(surface.governance_findings)
        return tuple(findings)

    @property
    def findings(self) -> Tuple[OpenSpecRoutingFinding, ...]:
        """Return flattened routing diagnostics.

        Returns:
            Tuple[OpenSpecRoutingFinding, ...]: Computed result.
        """
        findings = []
        for surface in self.routing_surfaces:
            findings.extend(surface.findings)
        return tuple(findings)


# ============================================================================
# Public API
# ============================================================================


def build_changed_routing_surface_aggregate(
    change_aggregates: Sequence[OpenSpecChangeAggregate],
) -> OpenSpecChangedRoutingSurfaceAggregate:
    """Return one changed-scope routing aggregate from change aggregates.

    Args:
        change_aggregates (Sequence[OpenSpecChangeAggregate]): Change aggregates to project.

    Returns:
        OpenSpecChangedRoutingSurfaceAggregate: Routing aggregate for the changed scope.
    """
    return OpenSpecChangedRoutingSurfaceAggregate(
        routing_surfaces=tuple(aggregate.routing_surface for aggregate in change_aggregates),
    )
