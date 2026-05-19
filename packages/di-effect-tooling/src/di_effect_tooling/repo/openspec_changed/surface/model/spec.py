"""Changed-scope OpenSpec spec aggregate."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen
from di_effect_tooling.repo.openspec_changed.surface.aggregation import flatten_values
from di_effect_tooling.repo.openspec_spec.delta.path_audit import OpenSpecSpecPathAudit
from di_effect_tooling.repo.openspec_spec.validation.findings import OpenSpecSpecFinding

# ============================================================================
# Public API
# ============================================================================


@frozen
class OpenSpecChangedSpecAggregate:
    """Aggregated changed-scope OpenSpec spec validation view."""

    spec_path_audits: tuple[OpenSpecSpecPathAudit, ...] = ()

    @property
    def findings(self) -> tuple[OpenSpecSpecFinding, ...]:
        """Return flattened spec findings."""
        return flatten_values(audit.findings for audit in self.spec_path_audits)

    @property
    def blocking_findings(self) -> tuple[OpenSpecSpecFinding, ...]:
        """Return flattened blocking spec findings."""
        return tuple(finding for finding in self.findings if finding.is_blocking)
