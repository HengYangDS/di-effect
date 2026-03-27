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
from typing import Optional
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.openspec_change_aggregate import OpenSpecChangeAggregate
from di_effect_tooling.repo.openspec_change_findings import OPENSPEC_CHANGE_FINDING_ADVISORY
from di_effect_tooling.repo.openspec_change_findings import OPENSPEC_CHANGE_FINDING_PROPOSAL
from di_effect_tooling.repo.openspec_change_findings import OPENSPEC_CHANGE_FINDING_TASKS
from di_effect_tooling.repo.openspec_change_findings import OpenSpecChangeFinding
from di_effect_tooling.repo.openspec_change_findings import render_change_findings
from di_effect_tooling.repo.openspec_change_routing import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change_surface import ChangedRepoSurface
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
        surface (ChangedRepoSurface): Derived changed-path classification.
        surface_aggregate (Optional[OpenSpecChangedSurfaceAggregate]): Aggregate view over the changed path set.
        change_aggregates (Tuple[OpenSpecChangeAggregate, ...]): Active change aggregates referenced by the changed surface.
        change_findings (Tuple[OpenSpecChangeFinding, ...]): Flattened change-completeness findings for referenced active changes.
        content_findings (Tuple[OpenSpecSpecFinding, ...]): Changed OpenSpec markdown content findings.
        scaffold_findings (Tuple[OpenSpecChangeFinding, ...]): Required change scaffold findings kept for compatibility callers.
        routing_entries (Tuple[ChangeRoutingEntry, ...]): Flattened routing entries for referenced active changes.
        routing_findings (Tuple[OpenSpecRoutingFinding, ...]): Typed routing findings derived from the referenced active changes.
    """

    surface: ChangedRepoSurface
    surface_aggregate: Optional[OpenSpecChangedSurfaceAggregate] = None
    change_aggregates: Tuple[OpenSpecChangeAggregate, ...] = ()
    change_findings: Tuple[OpenSpecChangeFinding, ...] = ()
    content_findings: Tuple[OpenSpecSpecFinding, ...] = ()
    scaffold_findings: Tuple[OpenSpecChangeFinding, ...] = ()
    routing_entries: Tuple[ChangeRoutingEntry, ...] = ()
    routing_findings: Tuple[OpenSpecRoutingFinding, ...] = ()

    @property
    def spec_path_audits(self) -> Tuple[OpenSpecSpecPathAudit, ...]:
        """Return changed OpenSpec markdown path audits when available.

        Returns:
            Tuple[OpenSpecSpecPathAudit, ...]: Changed path audits, or an empty tuple.
        """
        if self.surface_aggregate is None:
            return ()
        return self.surface_aggregate.spec_path_audits

    @property
    def required_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return required change findings for compatibility with aggregate naming.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Required change findings.
        """
        return self.scaffold_findings

    @property
    def proposal_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return proposal consistency findings for referenced active changes.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Proposal findings.
        """
        return _change_findings_in_category(self.change_findings, OPENSPEC_CHANGE_FINDING_PROPOSAL)

    @property
    def tasks_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return tasks-state findings for referenced active changes.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Tasks findings.
        """
        return _change_findings_in_category(self.change_findings, OPENSPEC_CHANGE_FINDING_TASKS)

    @property
    def advisory_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return advisory change findings for referenced active changes.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Advisory findings.
        """
        return _change_findings_in_category(self.change_findings, OPENSPEC_CHANGE_FINDING_ADVISORY)

    @property
    def blocking_change_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return blocking change findings for gate decisions.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Blocking change findings.
        """
        return tuple(finding for finding in self.change_findings if finding.is_blocking)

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
    surface = surface_aggregate.surface
    if not surface.spec_touched:
        return OpenSpecSpecDeltaAudit(
            surface=surface,
            surface_aggregate=surface_aggregate,
        )

    return OpenSpecSpecDeltaAudit(
        surface=surface,
        surface_aggregate=surface_aggregate,
        change_aggregates=surface_aggregate.change_aggregates,
        change_findings=surface_aggregate.change_findings,
        content_findings=surface_aggregate.spec_findings,
        scaffold_findings=surface_aggregate.required_findings,
        routing_entries=surface_aggregate.routing_entries,
        routing_findings=surface_aggregate.routing_findings,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _change_findings_in_category(
    findings: Tuple[OpenSpecChangeFinding, ...],
    category: str,
) -> Tuple[OpenSpecChangeFinding, ...]:
    """Return change findings in one stable category.

    Args:
        findings (Tuple[OpenSpecChangeFinding, ...]): Change findings to filter.
        category (str): Target category.

    Returns:
        Tuple[OpenSpecChangeFinding, ...]: Findings in the requested category.
    """
    return tuple(finding for finding in findings if finding.category == category)
