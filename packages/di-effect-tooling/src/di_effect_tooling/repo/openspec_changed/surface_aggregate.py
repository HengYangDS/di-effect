"""Shared OpenSpec changed-surface aggregate helpers.

Responsibility: Combine changed-path surface facts, active change aggregates, and changed spec path audits.
Usage: Import from spec-delta checks and other OpenSpec changed-scope policy flows.
Boundary: Local filesystem inspection only through existing surface, change, and spec-path helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.openspec_change.aggregate import OpenSpecChangeAggregate
from di_effect_tooling.repo.openspec_change.aggregate import read_active_change_aggregate
from di_effect_tooling.repo.openspec_change.findings import OpenSpecChangeFinding
from di_effect_tooling.repo.openspec_change.routing import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change.routing_surface import OpenSpecChangeRoutingSurface
from di_effect_tooling.repo.openspec_change.surface import ChangedRepoSurface
from di_effect_tooling.repo.openspec_change.surface import classify_changed_surface
from di_effect_tooling.repo.openspec_changed.change_aggregate import OpenSpecChangedChangeAggregate
from di_effect_tooling.repo.openspec_changed.change_aggregate import build_changed_change_aggregate
from di_effect_tooling.repo.openspec_changed.routing_surface_aggregate import (
    OpenSpecChangedRoutingSurfaceAggregate,
)
from di_effect_tooling.repo.openspec_changed.routing_surface_aggregate import (
    build_changed_routing_surface_aggregate,
)
from di_effect_tooling.repo.openspec_changed.spec_aggregate import OpenSpecChangedSpecAggregate
from di_effect_tooling.repo.openspec_changed.spec_aggregate import build_changed_spec_aggregate
from di_effect_tooling.repo.openspec_routing_findings import OpenSpecRoutingFinding
from di_effect_tooling.repo.openspec_spec.findings import OpenSpecSpecFinding
from di_effect_tooling.repo.openspec_spec.path_audit import OpenSpecSpecPathAudit
from di_effect_tooling.repo.openspec_spec.path_audit import audit_openspec_markdown_paths
from di_effect_tooling.repo.spec_deltas_policy import CODE_PREFIXES
from di_effect_tooling.repo.spec_deltas_policy import IGNORED_PREFIXES
from di_effect_tooling.repo.spec_deltas_policy import SPEC_PREFIXES

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OpenSpecChangedSurfaceAggregate',
    'read_openspec_changed_surface_aggregate',
]

# ============================================================================
# Types and Constants
# ============================================================================


@frozen
class OpenSpecChangedSurfaceAggregate:
    """Aggregated changed-surface OpenSpec view.

    Attributes:
        surface (ChangedRepoSurface): Changed-path surface classification.
        changed_change_aggregate (OpenSpecChangedChangeAggregate): Flattened change aggregate
            referenced by the surface.
        routing_surface_aggregate (OpenSpecChangedRoutingSurfaceAggregate): Flattened routing
            surface aggregate referenced by the surface.
        changed_spec_aggregate (OpenSpecChangedSpecAggregate): Flattened spec aggregate referenced
            by the surface.
    """

    surface: ChangedRepoSurface
    changed_change_aggregate: OpenSpecChangedChangeAggregate = OpenSpecChangedChangeAggregate()
    routing_surface_aggregate: OpenSpecChangedRoutingSurfaceAggregate = (
        OpenSpecChangedRoutingSurfaceAggregate()
    )
    changed_spec_aggregate: OpenSpecChangedSpecAggregate = OpenSpecChangedSpecAggregate()

    @property
    def spec_path_audits(self) -> Tuple[OpenSpecSpecPathAudit, ...]:
        """Return changed OpenSpec markdown path audits.

        Returns:
            Tuple[OpenSpecSpecPathAudit, ...]: Computed result.
        """
        return self.changed_spec_aggregate.spec_path_audits

    @property
    def spec_findings(self) -> Tuple[OpenSpecSpecFinding, ...]:
        """Return flattened findings for changed OpenSpec markdown paths.

        Returns:
            Tuple[OpenSpecSpecFinding, ...]: Computed result.
        """
        return self.changed_spec_aggregate.findings

    @property
    def change_aggregates(self) -> Tuple[OpenSpecChangeAggregate, ...]:
        """Return active change aggregates referenced by the changed surface.

        Returns:
            Tuple[OpenSpecChangeAggregate, ...]: Computed result.
        """
        return self.changed_change_aggregate.change_aggregates

    @property
    def change_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened completeness findings for referenced active changes.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.changed_change_aggregate.findings

    @property
    def required_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened required-scaffold findings for referenced active changes.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.changed_change_aggregate.required_findings

    @property
    def proposal_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened proposal consistency findings for referenced active changes.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.changed_change_aggregate.proposal_findings

    @property
    def tasks_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened tasks status findings for referenced active changes.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.changed_change_aggregate.tasks_findings

    @property
    def advisory_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened advisory findings for referenced active changes.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.changed_change_aggregate.advisory_findings

    @property
    def routing_surfaces(self) -> Tuple[OpenSpecChangeRoutingSurface, ...]:
        """Return routing surfaces for referenced active changes.

        Returns:
            Tuple[OpenSpecChangeRoutingSurface, ...]: Computed result.
        """
        return self.routing_surface_aggregate.routing_surfaces

    @property
    def routing_entries(self) -> Tuple[ChangeRoutingEntry, ...]:
        """Return flattened routing entries for referenced active changes.

        Returns:
            Tuple[ChangeRoutingEntry, ...]: Computed result.
        """
        return self.routing_surface_aggregate.entries

    @property
    def routing_governance_findings(self) -> Tuple[OpenSpecRoutingFinding, ...]:
        """Return flattened gate-grade routing governance findings.

        Returns:
            Tuple[OpenSpecRoutingFinding, ...]: Computed result.
        """
        return self.routing_surface_aggregate.governance_findings

    @property
    def routing_findings(self) -> Tuple[OpenSpecRoutingFinding, ...]:
        """Return flattened routing findings for referenced active changes.

        Returns:
            Tuple[OpenSpecRoutingFinding, ...]: Computed result.
        """
        return self.routing_surface_aggregate.findings


# ============================================================================
# Public API
# ============================================================================


def read_openspec_changed_surface_aggregate(
    root: Path,
    changed_paths: Iterable[str],
    *,
    spec_prefixes: Iterable[str] = SPEC_PREFIXES,
    code_prefixes: Iterable[str] = CODE_PREFIXES,
    ignored_prefixes: Iterable[str] = IGNORED_PREFIXES,
) -> OpenSpecChangedSurfaceAggregate:
    """Return one aggregate for a changed path set under OpenSpec governance.

    Args:
        root (Path): Repository root.
        changed_paths (Iterable[str]): Changed repo-relative paths.
        spec_prefixes (Iterable[str]): Spec-governed path prefixes.
        code_prefixes (Iterable[str]): Code-governed path prefixes.
        ignored_prefixes (Iterable[str]): Code prefixes ignored by the gate.

    Returns:
        OpenSpecChangedSurfaceAggregate: Computed result.
    """
    surface = classify_changed_surface(
        root,
        changed_paths,
        spec_prefixes=spec_prefixes,
        code_prefixes=code_prefixes,
        ignored_prefixes=ignored_prefixes,
    )
    if not surface.spec_touched:
        return OpenSpecChangedSurfaceAggregate(surface=surface)

    change_aggregates = tuple(
        read_active_change_aggregate(folder) for folder in surface.active_change_dirs
    )
    changed_change_aggregate = build_changed_change_aggregate(change_aggregates)
    changed_spec_aggregate = build_changed_spec_aggregate(
        audit_openspec_markdown_paths(root, surface.normalized_paths)
    )
    return OpenSpecChangedSurfaceAggregate(
        surface=surface,
        changed_change_aggregate=changed_change_aggregate,
        routing_surface_aggregate=build_changed_routing_surface_aggregate(change_aggregates),
        changed_spec_aggregate=changed_spec_aggregate,
    )
