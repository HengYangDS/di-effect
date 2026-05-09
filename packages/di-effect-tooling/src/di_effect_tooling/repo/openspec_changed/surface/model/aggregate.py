"""Changed-surface OpenSpec aggregate."""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.openspec_change.model.findings import OpenSpecChangeFinding
from di_effect_tooling.repo.openspec_change.model.findings import render_change_findings
from di_effect_tooling.repo.openspec_change.routing.entries.model import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change.routing.findings.model import OpenSpecRoutingFinding
from di_effect_tooling.repo.openspec_change.routing.findings.model import render_routing_findings
from di_effect_tooling.repo.openspec_change.routing.surface import OpenSpecChangeRoutingSurface
from di_effect_tooling.repo.openspec_change.surface.aggregate import OpenSpecChangeSurfaceAggregate
from di_effect_tooling.repo.openspec_change.surface.changed import ChangedRepoSurface
from di_effect_tooling.repo.openspec_changed.surface.model.change import (
    OpenSpecChangedChangeAggregate,
)
from di_effect_tooling.repo.openspec_changed.surface.model.routing import (
    OpenSpecChangedRoutingSurfaceAggregate,
)
from di_effect_tooling.repo.openspec_changed.surface.model.spec import OpenSpecChangedSpecAggregate
from di_effect_tooling.repo.openspec_spec.delta.path_audit import OpenSpecSpecPathAudit
from di_effect_tooling.repo.openspec_spec.validation.findings import OpenSpecSpecFinding
from di_effect_tooling.repo.openspec_spec.validation.findings import render_spec_findings

# ============================================================================
# Public API
# ============================================================================


@frozen
class OpenSpecChangedSurfaceAggregate:
    """Aggregated changed-surface OpenSpec view."""

    surface: ChangedRepoSurface
    changed_change_aggregate: OpenSpecChangedChangeAggregate = OpenSpecChangedChangeAggregate()
    routing_surface_aggregate: OpenSpecChangedRoutingSurfaceAggregate = (
        OpenSpecChangedRoutingSurfaceAggregate()
    )
    changed_spec_aggregate: OpenSpecChangedSpecAggregate = OpenSpecChangedSpecAggregate()

    @property
    def spec_path_audits(self) -> Tuple[OpenSpecSpecPathAudit, ...]:
        """Return changed OpenSpec markdown path audits."""
        return self.changed_spec_aggregate.spec_path_audits

    @property
    def spec_findings(self) -> Tuple[OpenSpecSpecFinding, ...]:
        """Return flattened findings for changed OpenSpec markdown paths."""
        return self.changed_spec_aggregate.findings

    @property
    def content_findings(self) -> Tuple[OpenSpecSpecFinding, ...]:
        """Return changed OpenSpec markdown findings for spec-delta callers."""
        return self.spec_findings

    @property
    def change_aggregates(self) -> Tuple[OpenSpecChangeSurfaceAggregate, ...]:
        """Return active change surface aggregates referenced by the changed surface."""
        return self.changed_change_aggregate.change_aggregates

    @property
    def change_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened completeness findings for referenced active changes."""
        return self.changed_change_aggregate.findings

    @property
    def required_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened required-scaffold findings for referenced active changes."""
        return self.changed_change_aggregate.required_findings

    @property
    def proposal_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened proposal consistency findings for referenced active changes."""
        return self.changed_change_aggregate.proposal_findings

    @property
    def tasks_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened tasks status findings for referenced active changes."""
        return self.changed_change_aggregate.tasks_findings

    @property
    def advisory_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened advisory findings for referenced active changes."""
        return self.changed_change_aggregate.advisory_findings

    @property
    def scaffold_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened scaffold findings for spec-delta callers."""
        return self.required_findings

    @property
    def blocking_change_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened blocking change findings for gate decisions."""
        return self.changed_change_aggregate.blocking_findings

    @property
    def routing_surfaces(self) -> Tuple[OpenSpecChangeRoutingSurface, ...]:
        """Return routing surfaces for referenced active changes."""
        return self.routing_surface_aggregate.routing_surfaces

    @property
    def routing_entries(self) -> Tuple[ChangeRoutingEntry, ...]:
        """Return flattened routing entries for referenced active changes."""
        return self.routing_surface_aggregate.entries

    @property
    def routing_governance_findings(self) -> Tuple[OpenSpecRoutingFinding, ...]:
        """Return flattened gate-grade routing governance findings."""
        return self.routing_surface_aggregate.governance_findings

    @property
    def routing_findings(self) -> Tuple[OpenSpecRoutingFinding, ...]:
        """Return flattened routing findings for referenced active changes."""
        return self.routing_surface_aggregate.findings

    @property
    def change_issues(self) -> Tuple[str, ...]:
        """Return rendered blocking change findings for gate callers."""
        return render_change_findings(self.blocking_change_findings)

    @property
    def content_issues(self) -> Tuple[str, ...]:
        """Return rendered changed-spec findings for gate callers."""
        return render_spec_findings(self.content_findings)

    @property
    def scaffold_issues(self) -> Tuple[str, ...]:
        """Return rendered scaffold findings for property callers."""
        return render_change_findings(self.scaffold_findings)

    @property
    def routing_issues(self) -> Tuple[str, ...]:
        """Return rendered routing findings for diagnostic callers."""
        return render_routing_findings(self.routing_findings)

    @property
    def routing_governance_issues(self) -> Tuple[str, ...]:
        """Return rendered routing governance findings for diagnostic callers."""
        return render_routing_findings(self.routing_governance_findings)

    @property
    def issues(self) -> Tuple[str, ...]:
        """Return all blocking gate findings in stable order."""
        return self.content_issues + self.change_issues
