"""Shared OpenSpec changed-spec aggregate helpers.

Responsibility: Combine changed-scope spec audits into one SSOT view.
Usage: Import from changed-surface and spec-delta policy flows.
Boundary: Pure value aggregation over precomputed spec-path audits.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Sequence
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.openspec_spec_findings import OpenSpecSpecFinding
from di_effect_tooling.repo.openspec_spec_path_audit import OpenSpecSpecPathAudit

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OpenSpecChangedSpecAggregate',
    'build_changed_spec_aggregate',
]

# ============================================================================
# Types and Constants
# ============================================================================


@frozen
class OpenSpecChangedSpecAggregate:
    """Aggregated changed-scope OpenSpec spec validation view.

    Attributes:
        spec_path_audits (Tuple[OpenSpecSpecPathAudit, ...]): Changed OpenSpec spec-path audits
            referenced by the changed scope.
    """

    spec_path_audits: Tuple[OpenSpecSpecPathAudit, ...] = ()

    @property
    def findings(self) -> Tuple[OpenSpecSpecFinding, ...]:
        """Return flattened spec findings.

        Returns:
            Tuple[OpenSpecSpecFinding, ...]: Computed result.
        """
        findings = []
        for audit in self.spec_path_audits:
            findings.extend(audit.findings)
        return tuple(findings)

    @property
    def blocking_findings(self) -> Tuple[OpenSpecSpecFinding, ...]:
        """Return flattened blocking spec findings.

        Returns:
            Tuple[OpenSpecSpecFinding, ...]: Computed result.
        """
        return tuple(finding for finding in self.findings if finding.is_blocking)


# ============================================================================
# Public API
# ============================================================================


def build_changed_spec_aggregate(
    spec_path_audits: Sequence[OpenSpecSpecPathAudit],
) -> OpenSpecChangedSpecAggregate:
    """Return one changed-scope spec aggregate from spec-path audits.

    Args:
        spec_path_audits (Sequence[OpenSpecSpecPathAudit]): Spec-path audits to project.

    Returns:
        OpenSpecChangedSpecAggregate: Spec aggregate for the changed scope.
    """
    return OpenSpecChangedSpecAggregate(spec_path_audits=tuple(spec_path_audits))
