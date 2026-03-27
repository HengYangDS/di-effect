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
from di_effect_tooling.repo.openspec_change_aggregate import OpenSpecChangeAggregate
from di_effect_tooling.repo.openspec_change_aggregate import read_active_change_aggregate
from di_effect_tooling.repo.openspec_change_findings import OpenSpecChangeFinding
from di_effect_tooling.repo.openspec_change_routing import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change_surface import ChangedRepoSurface
from di_effect_tooling.repo.openspec_change_surface import classify_changed_surface
from di_effect_tooling.repo.openspec_routing_findings import OpenSpecRoutingFinding
from di_effect_tooling.repo.openspec_spec_findings import OpenSpecSpecFinding
from di_effect_tooling.repo.openspec_spec_path_audit import OpenSpecSpecPathAudit
from di_effect_tooling.repo.openspec_spec_path_audit import audit_openspec_markdown_paths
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
        change_aggregates (Tuple[OpenSpecChangeAggregate, ...]): Active change aggregates referenced by the surface.
        spec_path_audits (Tuple[OpenSpecSpecPathAudit, ...]): Changed OpenSpec markdown path audits.
    """

    surface: ChangedRepoSurface
    change_aggregates: Tuple[OpenSpecChangeAggregate, ...] = ()
    spec_path_audits: Tuple[OpenSpecSpecPathAudit, ...] = ()

    @property
    def spec_findings(self) -> Tuple[OpenSpecSpecFinding, ...]:
        """Return flattened findings for changed OpenSpec markdown paths.

        Returns:
            Tuple[OpenSpecSpecFinding, ...]: Computed result.
        """
        findings = []
        for audit in self.spec_path_audits:
            findings.extend(audit.findings)
        return tuple(findings)

    @property
    def change_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened completeness findings for referenced active changes.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        findings = []
        for aggregate in self.change_aggregates:
            findings.extend(aggregate.findings)
        return tuple(findings)

    @property
    def required_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened required-scaffold findings for referenced active changes.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        findings = []
        for aggregate in self.change_aggregates:
            findings.extend(aggregate.required_findings)
        return tuple(findings)

    @property
    def proposal_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened proposal consistency findings for referenced active changes.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        findings = []
        for aggregate in self.change_aggregates:
            findings.extend(aggregate.proposal_findings)
        return tuple(findings)

    @property
    def tasks_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened tasks status findings for referenced active changes.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        findings = []
        for aggregate in self.change_aggregates:
            findings.extend(aggregate.tasks_findings)
        return tuple(findings)

    @property
    def advisory_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return flattened advisory findings for referenced active changes.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        findings = []
        for aggregate in self.change_aggregates:
            findings.extend(aggregate.advisory_findings)
        return tuple(findings)

    @property
    def routing_entries(self) -> Tuple[ChangeRoutingEntry, ...]:
        """Return flattened routing entries for referenced active changes.

        Returns:
            Tuple[ChangeRoutingEntry, ...]: Computed result.
        """
        entries = []
        for aggregate in self.change_aggregates:
            entries.extend(aggregate.routing_entries)
        return tuple(entries)

    @property
    def routing_findings(self) -> Tuple[OpenSpecRoutingFinding, ...]:
        """Return flattened routing findings for referenced active changes.

        Returns:
            Tuple[OpenSpecRoutingFinding, ...]: Computed result.
        """
        findings = []
        for aggregate in self.change_aggregates:
            findings.extend(aggregate.routing_findings)
        return tuple(findings)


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

    return OpenSpecChangedSurfaceAggregate(
        surface=surface,
        change_aggregates=tuple(
            read_active_change_aggregate(folder) for folder in surface.active_change_dirs
        ),
        spec_path_audits=audit_openspec_markdown_paths(root, surface.normalized_paths),
    )
