"""Changed-scope OpenSpec spec aggregate."""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.openspec_changed.surface.aggregation import flatten_values
from di_effect_tooling.repo.openspec_spec.delta.path_audit import OpenSpecSpecPathAudit
from di_effect_tooling.repo.openspec_spec.validation.findings import OpenSpecSpecFinding

# ============================================================================
# Public API
# ============================================================================


@frozen
class OpenSpecChangedSpecAggregate:
    """Aggregated changed-scope OpenSpec spec validation view."""

    spec_path_audits: Tuple[OpenSpecSpecPathAudit, ...] = ()

    @property
    def findings(self) -> Tuple[OpenSpecSpecFinding, ...]:
        """Return flattened spec findings."""
        return flatten_values(audit.findings for audit in self.spec_path_audits)

    @property
    def blocking_findings(self) -> Tuple[OpenSpecSpecFinding, ...]:
        """Return flattened blocking spec findings."""
        return tuple(finding for finding in self.findings if finding.is_blocking)
