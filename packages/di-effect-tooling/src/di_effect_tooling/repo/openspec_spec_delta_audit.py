"""Shared OpenSpec spec-delta gate audit helpers.

Responsibility: Audit changed paths for spec-delta gate decisions using shared OpenSpec validators.
Usage: Import from repo-local spec-delta checks and related policy runners.
Boundary: Local filesystem inspection only; no subprocess or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.openspec_change_aggregate import OpenSpecChangeAggregate
from di_effect_tooling.repo.openspec_change_findings import OpenSpecChangeFinding
from di_effect_tooling.repo.openspec_change_findings import render_change_findings
from di_effect_tooling.repo.openspec_change_routing import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change_routing_surface import OpenSpecChangeRoutingSurface
from di_effect_tooling.repo.openspec_change_surface import ChangedRepoSurface
from di_effect_tooling.repo.openspec_changed_change_aggregate import OpenSpecChangedChangeAggregate
from di_effect_tooling.repo.openspec_changed_routing_surface_aggregate import (
    OpenSpecChangedRoutingSurfaceAggregate,
)
from di_effect_tooling.repo.openspec_changed_spec_aggregate import OpenSpecChangedSpecAggregate
from di_effect_tooling.repo.openspec_changed_surface_aggregate import (
    OpenSpecChangedSurfaceAggregate,
)
from di_effect_tooling.repo.openspec_changed_surface_aggregate import (
    read_openspec_changed_surface_aggregate,
)
from di_effect_tooling.repo.openspec_routing_findings import OpenSpecRoutingFinding
from di_effect_tooling.repo.openspec_routing_findings import render_routing_findings
from di_effect_tooling.repo.openspec_spec_findings import OpenSpecSpecFinding
from di_effect_tooling.repo.openspec_spec_findings import render_spec_findings
from di_effect_tooling.repo.openspec_spec_path_audit import OpenSpecSpecPathAudit
from di_effect_tooling.repo.spec_deltas_policy import CODE_PREFIXES
from di_effect_tooling.repo.spec_deltas_policy import IGNORED_PREFIXES
from di_effect_tooling.repo.spec_deltas_policy import SPEC_PREFIXES

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OpenSpecSpecDeltaAudit',
    'audit_openspec_spec_delta',
]

# ============================================================================
# Types and Constants
# ============================================================================


@frozen
class OpenSpecSpecDeltaAudit:
    """Audit result for one spec-delta gate evaluation.

    Attributes:
        surface_aggregate (OpenSpecChangedSurfaceAggregate): Aggregate view over the changed path
            set.
    """

    surface_aggregate: OpenSpecChangedSurfaceAggregate

    @property
    def surface(self) -> ChangedRepoSurface:
        """Return derived changed-path classification.

        Returns:
            ChangedRepoSurface: Derived changed-path classification.
        """
        return self.surface_aggregate.surface

    @property
    def changed_change_aggregate(self) -> OpenSpecChangedChangeAggregate:
        """Return flattened change aggregate for referenced active changes.

        Returns:
            OpenSpecChangedChangeAggregate: Changed-scope change aggregate.
        """
        return self.surface_aggregate.changed_change_aggregate

    @property
    def routing_surface_aggregate(self) -> OpenSpecChangedRoutingSurfaceAggregate:
        """Return flattened routing aggregate for referenced active changes.

        Returns:
            OpenSpecChangedRoutingSurfaceAggregate: Changed-scope routing aggregate.
        """
        return self.surface_aggregate.routing_surface_aggregate

    @property
    def changed_spec_aggregate(self) -> OpenSpecChangedSpecAggregate:
        """Return flattened spec aggregate for changed OpenSpec markdown paths.

        Returns:
            OpenSpecChangedSpecAggregate: Changed-scope spec aggregate.
        """
        return self.surface_aggregate.changed_spec_aggregate

    @property
    def spec_path_audits(self) -> Tuple[OpenSpecSpecPathAudit, ...]:
        """Return changed OpenSpec markdown path audits when available.

        Returns:
            Tuple[OpenSpecSpecPathAudit, ...]: Changed path audits.
        """
        return self.changed_spec_aggregate.spec_path_audits

    @property
    def spec_findings(self) -> Tuple[OpenSpecSpecFinding, ...]:
        """Return changed OpenSpec markdown findings in ontology-first naming.

        Returns:
            Tuple[OpenSpecSpecFinding, ...]: Changed spec findings.
        """
        return self.changed_spec_aggregate.findings

    @property
    def change_aggregates(self) -> Tuple[OpenSpecChangeAggregate, ...]:
        """Return active change aggregates referenced by the changed surface.

        Returns:
            Tuple[OpenSpecChangeAggregate, ...]: Referenced change aggregates.
        """
        return self.changed_change_aggregate.change_aggregates

    @property
    def change_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened change-completeness findings for referenced active changes.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Change findings.
        """
        return self.changed_change_aggregate.findings

    @property
    def required_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return required change findings for compatibility with aggregate naming.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Required change findings.
        """
        return self.changed_change_aggregate.required_findings

    @property
    def scaffold_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return required change findings for compatibility callers.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Required change findings.
        """
        return self.required_findings

    @property
    def routing_surfaces(self) -> Tuple[OpenSpecChangeRoutingSurface, ...]:
        """Return routing surfaces for referenced active changes.

        Returns:
            Tuple[OpenSpecChangeRoutingSurface, ...]: Routing surfaces.
        """
        return self.routing_surface_aggregate.routing_surfaces

    @property
    def routing_entries(self) -> Tuple[ChangeRoutingEntry, ...]:
        """Return flattened routing entries for referenced active changes.

        Returns:
            Tuple[ChangeRoutingEntry, ...]: Routing entries.
        """
        return self.routing_surface_aggregate.entries

    @property
    def routing_governance_findings(self) -> Tuple[OpenSpecRoutingFinding, ...]:
        """Return gate-grade routing governance findings for referenced active changes.

        Returns:
            Tuple[OpenSpecRoutingFinding, ...]: Routing governance findings.
        """
        return self.routing_surface_aggregate.governance_findings

    @property
    def routing_findings(self) -> Tuple[OpenSpecRoutingFinding, ...]:
        """Return typed routing findings for referenced active changes.

        Returns:
            Tuple[OpenSpecRoutingFinding, ...]: Routing findings.
        """
        return self.routing_surface_aggregate.findings

    @property
    def proposal_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return proposal consistency findings for referenced active changes.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Proposal findings.
        """
        return self.changed_change_aggregate.proposal_findings

    @property
    def tasks_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return tasks-state findings for referenced active changes.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Tasks findings.
        """
        return self.changed_change_aggregate.tasks_findings

    @property
    def advisory_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return advisory change findings for referenced active changes.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Advisory findings.
        """
        return self.changed_change_aggregate.advisory_findings

    @property
    def blocking_change_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return blocking change findings for gate decisions.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Blocking change findings.
        """
        return self.changed_change_aggregate.blocking_findings

    @property
    def change_issues(self) -> Tuple[str, ...]:
        """Return rendered blocking change finding lines.

        Returns:
            Tuple[str, ...]: Rendered blocking change finding lines.
        """
        return render_change_findings(self.blocking_change_findings)

    @property
    def content_issues(self) -> Tuple[str, ...]:
        """Return rendered content findings for compatibility callers.

        Returns:
            Tuple[str, ...]: Rendered content finding lines.
        """
        return render_spec_findings(self.content_findings)

    @property
    def content_findings(self) -> Tuple[OpenSpecSpecFinding, ...]:
        """Return changed OpenSpec markdown findings for gate-compatibility callers.

        Returns:
            Tuple[OpenSpecSpecFinding, ...]: Changed content findings.
        """
        return self.spec_findings

    @property
    def scaffold_issues(self) -> Tuple[str, ...]:
        """Return rendered scaffold findings for compatibility callers.

        Returns:
            Tuple[str, ...]: Rendered scaffold finding lines.
        """
        return render_change_findings(self.scaffold_findings)

    @property
    def routing_issues(self) -> Tuple[str, ...]:
        """Return rendered routing findings for diagnostic callers.

        Returns:
            Tuple[str, ...]: Rendered routing finding lines.
        """
        return render_routing_findings(self.routing_findings)

    @property
    def routing_governance_issues(self) -> Tuple[str, ...]:
        """Return rendered routing governance findings for diagnostic callers.

        Returns:
            Tuple[str, ...]: Rendered routing governance finding lines.
        """
        return render_routing_findings(self.routing_governance_findings)

    @property
    def issues(self) -> Tuple[str, ...]:
        """Return all blocking findings in stable order.

        Returns:
            Tuple[str, ...]: Combined content and scaffold findings.
        """
        return self.content_issues + self.change_issues


# ============================================================================
# Public API
# ============================================================================


def audit_openspec_spec_delta(
    root: Path,
    changed_paths: Iterable[str],
    *,
    spec_prefixes: Iterable[str] = SPEC_PREFIXES,
    code_prefixes: Iterable[str] = CODE_PREFIXES,
    ignored_prefixes: Iterable[str] = IGNORED_PREFIXES,
) -> OpenSpecSpecDeltaAudit:
    """Audit changed paths for the OpenSpec spec-delta gate.

    Args:
        root (Path): Repository root.
        changed_paths (Iterable[str]): Changed repo-relative paths.
        spec_prefixes (Iterable[str]): Spec-governed path prefixes.
        code_prefixes (Iterable[str]): Code-governed path prefixes.
        ignored_prefixes (Iterable[str]): Code prefixes ignored by the gate.

    Returns:
        OpenSpecSpecDeltaAudit: Audit result for the changed path set.
    """
    surface_aggregate = read_openspec_changed_surface_aggregate(
        root,
        changed_paths,
        spec_prefixes=spec_prefixes,
        code_prefixes=code_prefixes,
        ignored_prefixes=ignored_prefixes,
    )
    return OpenSpecSpecDeltaAudit(surface_aggregate=surface_aggregate)
