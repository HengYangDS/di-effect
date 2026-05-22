"""Changed-surface OpenSpec aggregate."""

# ============================================================================
# Imports
# ============================================================================

from attrs import field
from attrs import frozen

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
    changed_change_aggregate: OpenSpecChangedChangeAggregate = field(
        factory=OpenSpecChangedChangeAggregate
    )
    routing_surface_aggregate: OpenSpecChangedRoutingSurfaceAggregate = field(
        factory=OpenSpecChangedRoutingSurfaceAggregate
    )
    changed_spec_aggregate: OpenSpecChangedSpecAggregate = field(
        factory=OpenSpecChangedSpecAggregate
    )

    @property
    def spec_path_audits(self) -> tuple[OpenSpecSpecPathAudit, ...]:
        """Return changed OpenSpec markdown path audits."""
        return self.changed_spec_aggregate.spec_path_audits

    @property
    def spec_findings(self) -> tuple[OpenSpecSpecFinding, ...]:
        """Return flattened findings for changed OpenSpec markdown paths."""
        return self.changed_spec_aggregate.findings

    @property
    def content_findings(self) -> tuple[OpenSpecSpecFinding, ...]:
        """Return changed OpenSpec markdown findings for spec-delta callers."""
        return self.spec_findings

    @property
    def change_aggregates(self) -> tuple[OpenSpecChangeSurfaceAggregate, ...]:
        """Return active change surface aggregates referenced by the changed surface."""
        return self.changed_change_aggregate.change_aggregates

    @property
    def change_findings(self) -> tuple[OpenSpecChangeFinding, ...]:
        """Return flattened completeness findings for referenced active changes."""
        return self.changed_change_aggregate.findings

    @property
    def required_findings(self) -> tuple[OpenSpecChangeFinding, ...]:
        """Return flattened required-scaffold findings for referenced active changes."""
        return self.changed_change_aggregate.required_findings

    @property
    def proposal_findings(self) -> tuple[OpenSpecChangeFinding, ...]:
        """Return flattened proposal consistency findings for referenced active changes."""
        return self.changed_change_aggregate.proposal_findings

    @property
    def tasks_findings(self) -> tuple[OpenSpecChangeFinding, ...]:
        """Return flattened tasks status findings for referenced active changes."""
        return self.changed_change_aggregate.tasks_findings

    @property
    def advisory_findings(self) -> tuple[OpenSpecChangeFinding, ...]:
        """Return flattened advisory findings for referenced active changes."""
        return self.changed_change_aggregate.advisory_findings

    @property
    def scaffold_findings(self) -> tuple[OpenSpecChangeFinding, ...]:
        """Return flattened scaffold findings for spec-delta callers."""
        return self.required_findings

    @property
    def blocking_change_findings(self) -> tuple[OpenSpecChangeFinding, ...]:
        """Return flattened blocking change findings for gate decisions."""
        return self.changed_change_aggregate.blocking_findings

    @property
    def routing_surfaces(self) -> tuple[OpenSpecChangeRoutingSurface, ...]:
        """Return routing surfaces for referenced active changes."""
        return self.routing_surface_aggregate.routing_surfaces

    @property
    def routing_entries(self) -> tuple[ChangeRoutingEntry, ...]:
        """Return flattened routing entries for referenced active changes."""
        return self.routing_surface_aggregate.entries

    @property
    def routing_governance_findings(self) -> tuple[OpenSpecRoutingFinding, ...]:
        """Return flattened gate-grade routing governance findings."""
        return self.routing_surface_aggregate.governance_findings

    @property
    def routing_findings(self) -> tuple[OpenSpecRoutingFinding, ...]:
        """Return flattened routing findings for referenced active changes."""
        return self.routing_surface_aggregate.findings

    @property
    def change_issues(self) -> tuple[str, ...]:
        """Return rendered blocking change findings for gate callers."""
        return render_change_findings(self.blocking_change_findings)

    @property
    def content_issues(self) -> tuple[str, ...]:
        """Return rendered changed-spec findings for gate callers."""
        return render_spec_findings(self.content_findings)

    @property
    def scaffold_issues(self) -> tuple[str, ...]:
        """Return rendered scaffold findings for property callers."""
        return render_change_findings(self.scaffold_findings)

    @property
    def routing_issues(self) -> tuple[str, ...]:
        """Return rendered routing findings for diagnostic callers."""
        return render_routing_findings(self.routing_findings)

    @property
    def routing_governance_issues(self) -> tuple[str, ...]:
        """Return rendered routing governance findings for diagnostic callers."""
        return render_routing_findings(self.routing_governance_findings)

    @property
    def issues(self) -> tuple[str, ...]:
        """Return all blocking gate findings in stable order."""
        return self.content_issues + self.change_issues
