"""Changed-scope OpenSpec change aggregate."""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.openspec_change.model.findings import OpenSpecChangeFinding
from di_effect_tooling.repo.openspec_change.surface.aggregate import OpenSpecChangeSurfaceAggregate
from di_effect_tooling.repo.openspec_changed.surface.aggregation import flatten_values

# ============================================================================
# Public API
# ============================================================================


@frozen
class OpenSpecChangedChangeAggregate:
    """Aggregated changed-scope change-completeness view."""

    change_aggregates: Tuple[OpenSpecChangeSurfaceAggregate, ...] = ()

    @property
    def findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened change findings."""
        return flatten_values(aggregate.findings for aggregate in self.change_aggregates)

    @property
    def required_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened required-scaffold findings."""
        return flatten_values(aggregate.required_findings for aggregate in self.change_aggregates)

    @property
    def proposal_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened proposal consistency findings."""
        return flatten_values(aggregate.proposal_findings for aggregate in self.change_aggregates)

    @property
    def tasks_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened tasks status findings."""
        return flatten_values(aggregate.tasks_findings for aggregate in self.change_aggregates)

    @property
    def advisory_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened advisory findings."""
        return flatten_values(aggregate.advisory_findings for aggregate in self.change_aggregates)

    @property
    def blocking_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened blocking change findings."""
        return tuple(finding for finding in self.findings if finding.is_blocking)
