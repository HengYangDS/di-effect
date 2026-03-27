"""Shared OpenSpec changed-change aggregate helpers.

Responsibility: Combine changed-scope change aggregates into one SSOT view.
Usage: Import from changed-surface and spec-delta policy flows.
Boundary: Pure value aggregation over precomputed change aggregates.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Sequence
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.openspec_change_aggregate import OpenSpecChangeAggregate
from di_effect_tooling.repo.openspec_change_findings import OpenSpecChangeFinding

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OpenSpecChangedChangeAggregate',
    'build_changed_change_aggregate',
]

# ============================================================================
# Types and Constants
# ============================================================================


@frozen
class OpenSpecChangedChangeAggregate:
    """Aggregated changed-scope change-completeness view.

    Attributes:
        change_aggregates (Tuple[OpenSpecChangeAggregate, ...]): Change aggregates referenced by
            the changed scope.
    """

    change_aggregates: Tuple[OpenSpecChangeAggregate, ...] = ()

    @property
    def findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened change findings.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        findings = []
        for aggregate in self.change_aggregates:
            findings.extend(aggregate.findings)
        return tuple(findings)

    @property
    def required_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened required-scaffold findings.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        findings = []
        for aggregate in self.change_aggregates:
            findings.extend(aggregate.required_findings)
        return tuple(findings)

    @property
    def proposal_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened proposal consistency findings.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        findings = []
        for aggregate in self.change_aggregates:
            findings.extend(aggregate.proposal_findings)
        return tuple(findings)

    @property
    def tasks_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened tasks status findings.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        findings = []
        for aggregate in self.change_aggregates:
            findings.extend(aggregate.tasks_findings)
        return tuple(findings)

    @property
    def advisory_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened advisory findings.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        findings = []
        for aggregate in self.change_aggregates:
            findings.extend(aggregate.advisory_findings)
        return tuple(findings)

    @property
    def blocking_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened blocking findings.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return tuple(finding for finding in self.findings if finding.is_blocking)


# ============================================================================
# Public API
# ============================================================================


def build_changed_change_aggregate(
    change_aggregates: Sequence[OpenSpecChangeAggregate],
) -> OpenSpecChangedChangeAggregate:
    """Return one changed-scope change aggregate from change aggregates.

    Args:
        change_aggregates (Sequence[OpenSpecChangeAggregate]): Change aggregates to project.

    Returns:
        OpenSpecChangedChangeAggregate: Change aggregate for the changed scope.
    """
    return OpenSpecChangedChangeAggregate(change_aggregates=tuple(change_aggregates))
