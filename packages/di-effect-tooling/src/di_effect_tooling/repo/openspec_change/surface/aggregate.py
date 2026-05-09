"""OpenSpec change-surface aggregate owner.

Responsibility: define, build, and read active OpenSpec change-surface aggregates.
Usage: import from changed-surface projections, completeness checks, and focused aggregate tests.
Boundary: one semantic owner for aggregate data, construction, and repository-folder reads; routing, spec, and snapshot subdomains stay external.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.openspec_change.model.findings import OPENSPEC_CHANGE_FINDING_ADVISORY
from di_effect_tooling.repo.openspec_change.model.findings import OPENSPEC_CHANGE_FINDING_ERROR
from di_effect_tooling.repo.openspec_change.model.findings import OPENSPEC_CHANGE_FINDING_PROPOSAL
from di_effect_tooling.repo.openspec_change.model.findings import OPENSPEC_CHANGE_FINDING_REQUIRED
from di_effect_tooling.repo.openspec_change.model.findings import OPENSPEC_CHANGE_FINDING_TASKS
from di_effect_tooling.repo.openspec_change.model.findings import OPENSPEC_CHANGE_FINDING_WARNING
from di_effect_tooling.repo.openspec_change.model.findings import OpenSpecChangeFinding
from di_effect_tooling.repo.openspec_change.model.findings import relative_change_folder
from di_effect_tooling.repo.openspec_change.model.findings import render_change_findings
from di_effect_tooling.repo.openspec_change.model.snapshot import OpenSpecChangeSnapshot
from di_effect_tooling.repo.openspec_change.model.snapshot import read_openspec_change_snapshot
from di_effect_tooling.repo.openspec_change.routing.entries.model import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change.routing.findings.model import (
    OPENSPEC_ROUTING_FINDING_GOVERNANCE,
)
from di_effect_tooling.repo.openspec_change.routing.findings.model import OpenSpecRoutingFinding
from di_effect_tooling.repo.openspec_change.routing.surface import OpenSpecChangeRoutingSurface
from di_effect_tooling.repo.openspec_change.routing.surface import build_change_routing_surface
from di_effect_tooling.repo.openspec_change.routing.surface import (
    read_change_routing_surface_for_change_folder,
)
from di_effect_tooling.repo.openspec_change.surface.changed import active_change_dirs
from di_effect_tooling.repo.openspec_change.surface.changed import infer_repo_root_from_change_dir
from di_effect_tooling.repo.openspec_spec.delta.path_audit import OpenSpecSpecPathAudit
from di_effect_tooling.repo.openspec_spec.delta.path_audit import audit_openspec_markdown_path
from di_effect_tooling.repo.openspec_spec.validation.findings import OpenSpecSpecFinding
from di_effect_tooling.repo.paths.strings import normalize_slash_path

# ============================================================================
# Public API
# ============================================================================


@frozen
class OpenSpecChangeSurfaceAggregate:
    """Aggregated active OpenSpec single-change surface."""

    snapshot: OpenSpecChangeSnapshot
    routing_surface: OpenSpecChangeRoutingSurface = OpenSpecChangeRoutingSurface()
    delta_spec_audits: Tuple[OpenSpecSpecPathAudit, ...] = ()
    findings: Tuple[OpenSpecChangeFinding, ...] = ()

    @property
    def folder(self) -> Path:
        """Return the active change folder path."""
        return self.snapshot.folder

    @property
    def relative_folder(self) -> str:
        """Return the slash-normalized active change folder path."""
        return relative_change_folder(self.folder)

    @property
    def error_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return blocking findings for the change."""
        return tuple(finding for finding in self.findings if finding.is_blocking)

    @property
    def warning_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return advisory findings for the change."""
        return tuple(finding for finding in self.findings if not finding.is_blocking)

    @property
    def required_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return required-scaffold findings for the change."""
        return _findings_in_category(self.findings, OPENSPEC_CHANGE_FINDING_REQUIRED)

    @property
    def proposal_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return proposal consistency findings for the change."""
        return _findings_in_category(self.findings, OPENSPEC_CHANGE_FINDING_PROPOSAL)

    @property
    def tasks_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return tasks status block findings for the change."""
        return _findings_in_category(self.findings, OPENSPEC_CHANGE_FINDING_TASKS)

    @property
    def advisory_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return advisory findings for the change."""
        return _findings_in_category(self.findings, OPENSPEC_CHANGE_FINDING_ADVISORY)

    @property
    def routing_entries(self) -> Tuple[ChangeRoutingEntry, ...]:
        """Return routed proposal entries owned by the change."""
        return self.routing_surface.entries

    @property
    def routing_governance_findings(self) -> Tuple[OpenSpecRoutingFinding, ...]:
        """Return gate-grade routing governance findings for the change."""
        return self.routing_surface.governance_findings

    @property
    def routing_findings(self) -> Tuple[OpenSpecRoutingFinding, ...]:
        """Return typed routing diagnostics for the change."""
        return self.routing_surface.findings

    @property
    def delta_spec_findings(self) -> Tuple[OpenSpecSpecFinding, ...]:
        """Return flattened delta-spec findings owned by the change."""
        findings = []
        for audit in self.delta_spec_audits:
            findings.extend(audit.findings)
        return tuple(findings)

    @property
    def errors(self) -> Tuple[str, ...]:
        """Return blocking finding lines for property callers."""
        return render_change_findings(self.error_findings)

    @property
    def warnings(self) -> Tuple[str, ...]:
        """Return advisory finding lines for property callers."""
        return render_change_findings(self.warning_findings)


def build_change_surface_aggregate(
    snapshot: OpenSpecChangeSnapshot,
    *,
    routing_surface: Optional[OpenSpecChangeRoutingSurface] = None,
    routing_entries: Optional[Tuple[ChangeRoutingEntry, ...]] = None,
    delta_spec_audits: Tuple[OpenSpecSpecPathAudit, ...] = (),
) -> OpenSpecChangeSurfaceAggregate:
    """Return one surface aggregate for an active OpenSpec change snapshot."""
    resolved_routing_surface = _resolve_routing_surface(
        snapshot.folder,
        routing_surface=routing_surface,
        routing_entries=routing_entries,
    )
    findings = []
    findings.extend(_required_snapshot_findings(snapshot))
    findings.extend(
        _proposal_capability_findings(
            snapshot,
            routing_surface=resolved_routing_surface,
        )
    )
    findings.extend(_tasks_status_findings(snapshot))
    findings.extend(_advisory_findings(snapshot, routing_surface=resolved_routing_surface))
    return OpenSpecChangeSurfaceAggregate(
        snapshot=snapshot,
        routing_surface=resolved_routing_surface,
        delta_spec_audits=delta_spec_audits,
        findings=tuple(findings),
    )


def read_active_change_surface_aggregates(root: Path) -> Tuple[OpenSpecChangeSurfaceAggregate, ...]:
    """Return surface aggregates for all active OpenSpec change folders."""
    return tuple(read_change_surface_aggregate(folder) for folder in active_change_dirs(root))


def read_change_surface_aggregate(folder: Path) -> OpenSpecChangeSurfaceAggregate:
    """Return one surface aggregate for an active OpenSpec change folder."""
    snapshot = read_openspec_change_snapshot(folder)
    root = infer_repo_root_from_change_dir(folder)
    return build_change_surface_aggregate(
        snapshot,
        delta_spec_audits=tuple(
            audit_openspec_markdown_path(root, _relative_path_under_folder(folder, path))
            for path in snapshot.delta_spec_paths
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _findings_in_category(
    findings: Tuple[OpenSpecChangeFinding, ...],
    category: str,
) -> Tuple[OpenSpecChangeFinding, ...]:
    return tuple(finding for finding in findings if finding.category == category)


def _resolve_routing_surface(
    folder: Path,
    *,
    routing_surface: Optional[OpenSpecChangeRoutingSurface] = None,
    routing_entries: Optional[Tuple[ChangeRoutingEntry, ...]] = None,
) -> OpenSpecChangeRoutingSurface:
    if routing_surface is not None:
        return routing_surface
    if routing_entries is not None:
        return build_change_routing_surface(routing_entries)
    return read_change_routing_surface_for_change_folder(folder)


def _extract_capabilities_requiring_design(
    snapshot: OpenSpecChangeSnapshot,
    *,
    routing_surface: Optional[OpenSpecChangeRoutingSurface] = None,
    routing_entries: Optional[Tuple[ChangeRoutingEntry, ...]] = None,
) -> Tuple[str, ...]:
    resolved_routing_surface = _resolve_routing_surface(
        snapshot.folder,
        routing_surface=routing_surface,
        routing_entries=routing_entries,
    )
    new_capabilities = set(snapshot.new_capabilities)
    extract_capabilities = sorted(
        {
            entry.capability
            for entry in resolved_routing_surface.entries
            if entry.reuse == 'extract' and entry.capability not in new_capabilities
        }
    )
    return tuple(extract_capabilities)


def _proposal_capability_findings(
    snapshot: OpenSpecChangeSnapshot,
    *,
    routing_surface: Optional[OpenSpecChangeRoutingSurface] = None,
    routing_entries: Optional[Tuple[ChangeRoutingEntry, ...]] = None,
) -> Tuple[OpenSpecChangeFinding, ...]:
    folder = snapshot.folder
    rel = relative_change_folder(folder)
    resolved_routing_surface = _resolve_routing_surface(
        folder,
        routing_surface=routing_surface,
        routing_entries=routing_entries,
    )
    new_capabilities = set(snapshot.new_capabilities)
    modified_capabilities = set(snapshot.modified_capabilities)
    delta_capabilities = set(snapshot.delta_capabilities)
    findings = [
        OpenSpecChangeFinding(
            relative_folder=rel,
            severity=OPENSPEC_CHANGE_FINDING_ERROR,
            category=OPENSPEC_CHANGE_FINDING_PROPOSAL,
            code='proposal_contract_issue',
            message=issue,
        )
        for issue in snapshot.proposal_contract.issues
    ]
    findings.extend(
        _change_findings_from_routing_governance(
            resolved_routing_surface.governance_findings,
            relative_folder=rel,
        )
    )

    declared_capabilities = new_capabilities | modified_capabilities
    for capability in sorted(delta_capabilities - declared_capabilities):
        findings.append(
            OpenSpecChangeFinding(
                relative_folder=rel,
                severity=OPENSPEC_CHANGE_FINDING_ERROR,
                category=OPENSPEC_CHANGE_FINDING_PROPOSAL,
                code='undeclared_delta_capability',
                message=f'delta capability `{capability}` is not declared in proposal.md',
            )
        )
    for capability in sorted(declared_capabilities - delta_capabilities):
        findings.append(
            OpenSpecChangeFinding(
                relative_folder=rel,
                severity=OPENSPEC_CHANGE_FINDING_ERROR,
                category=OPENSPEC_CHANGE_FINDING_PROPOSAL,
                code='missing_delta_for_declared_capability',
                message=f'proposal capability `{capability}` has no matching delta spec folder',
            )
        )

    if new_capabilities and not (folder / 'design.md').is_file():
        findings.append(
            OpenSpecChangeFinding(
                relative_folder=rel,
                severity=OPENSPEC_CHANGE_FINDING_ERROR,
                category=OPENSPEC_CHANGE_FINDING_PROPOSAL,
                code='missing_design_for_new_capabilities',
                message='design.md is required when introducing new capabilities ({})'.format(
                    ', '.join(sorted(new_capabilities))
                ),
            )
        )

    extract_capabilities = _extract_capabilities_requiring_design(
        snapshot,
        routing_surface=resolved_routing_surface,
    )
    if extract_capabilities and not (folder / 'design.md').is_file():
        findings.append(
            OpenSpecChangeFinding(
                relative_folder=rel,
                severity=OPENSPEC_CHANGE_FINDING_ERROR,
                category=OPENSPEC_CHANGE_FINDING_PROPOSAL,
                code='missing_design_for_extract_transition',
                message='design.md is required when proposal declares `reuse=extract` ({})'.format(
                    ', '.join(extract_capabilities)
                ),
            )
        )

    return tuple(findings)


def _required_snapshot_findings(
    snapshot: OpenSpecChangeSnapshot,
) -> Tuple[OpenSpecChangeFinding, ...]:
    rel = relative_change_folder(snapshot.folder)
    findings = []
    for artifact in snapshot.missing_required_artifacts:
        findings.append(
            OpenSpecChangeFinding(
                relative_folder=rel,
                severity=OPENSPEC_CHANGE_FINDING_ERROR,
                category=OPENSPEC_CHANGE_FINDING_REQUIRED,
                code='missing_required_artifact',
                message=f'missing required {artifact}',
            )
        )
    if not snapshot.has_delta_specs:
        findings.append(
            OpenSpecChangeFinding(
                relative_folder=rel,
                severity=OPENSPEC_CHANGE_FINDING_ERROR,
                category=OPENSPEC_CHANGE_FINDING_REQUIRED,
                code='missing_delta_spec',
                message='missing required spec delta under specs/<capability>/spec.md',
            )
        )
    return tuple(findings)


def _advisory_findings(
    snapshot: OpenSpecChangeSnapshot,
    *,
    routing_surface: Optional[OpenSpecChangeRoutingSurface] = None,
    routing_entries: Optional[Tuple[ChangeRoutingEntry, ...]] = None,
) -> Tuple[OpenSpecChangeFinding, ...]:
    if (snapshot.folder / 'design.md').exists() or snapshot.new_capabilities:
        return ()
    if _extract_capabilities_requiring_design(
        snapshot,
        routing_surface=routing_surface,
        routing_entries=routing_entries,
    ):
        return ()
    return (
        OpenSpecChangeFinding(
            relative_folder=relative_change_folder(snapshot.folder),
            severity=OPENSPEC_CHANGE_FINDING_WARNING,
            category=OPENSPEC_CHANGE_FINDING_ADVISORY,
            code='missing_design_advisory',
            message='no design.md (advisory - required for cross-boundary changes)',
        ),
    )


def _tasks_status_findings(snapshot: OpenSpecChangeSnapshot) -> Tuple[OpenSpecChangeFinding, ...]:
    if not snapshot.tasks_status.exists:
        return ()

    rel = relative_change_folder(snapshot.folder)
    status = snapshot.tasks_status
    findings = []

    if not status.has_checklist:
        findings.append(
            OpenSpecChangeFinding(
                relative_folder=rel,
                severity=OPENSPEC_CHANGE_FINDING_ERROR,
                category=OPENSPEC_CHANGE_FINDING_TASKS,
                code='tasks_missing_checklist',
                message='tasks.md contains no checklist items',
            )
        )

    if not status.has_progress:
        findings.append(
            OpenSpecChangeFinding(
                relative_folder=rel,
                severity=OPENSPEC_CHANGE_FINDING_ERROR,
                category=OPENSPEC_CHANGE_FINDING_TASKS,
                code='tasks_missing_progress',
                message='tasks.md missing Progress status line',
            )
        )
    elif not status.progress_matches_checklist:
        findings.append(
            OpenSpecChangeFinding(
                relative_folder=rel,
                severity=OPENSPEC_CHANGE_FINDING_ERROR,
                category=OPENSPEC_CHANGE_FINDING_TASKS,
                code='tasks_progress_mismatch',
                message=f'tasks.md progress {status.progress_done}/{status.progress_total} does not match checklist {status.checked_count}/{status.total_count}',
            )
        )

    if status.state is None:
        findings.append(
            OpenSpecChangeFinding(
                relative_folder=rel,
                severity=OPENSPEC_CHANGE_FINDING_ERROR,
                category=OPENSPEC_CHANGE_FINDING_TASKS,
                code='tasks_missing_state',
                message='tasks.md missing State status line',
            )
        )
    elif status.is_archived:
        findings.append(
            OpenSpecChangeFinding(
                relative_folder=rel,
                severity=OPENSPEC_CHANGE_FINDING_ERROR,
                category=OPENSPEC_CHANGE_FINDING_TASKS,
                code='tasks_declares_archived_state',
                message='active change tasks.md must not declare archived state',
            )
        )

    if status.checklist_is_complete:
        findings.append(
            OpenSpecChangeFinding(
                relative_folder=rel,
                severity=OPENSPEC_CHANGE_FINDING_ERROR,
                category=OPENSPEC_CHANGE_FINDING_TASKS,
                code='tasks_complete_archive_required',
                message=(
                    'all tasks are complete; archive the change with '
                    f'`openspec archive {snapshot.folder.name} --yes` (add `--skip-specs` only when '
                    'live specs are already synced or spec updates are not required)'
                ),
            )
        )

    return tuple(findings)


def _change_findings_from_routing_governance(
    findings: Tuple[OpenSpecRoutingFinding, ...],
    *,
    relative_folder: str,
) -> Tuple[OpenSpecChangeFinding, ...]:
    return tuple(
        OpenSpecChangeFinding(
            relative_folder=relative_folder,
            severity=OPENSPEC_CHANGE_FINDING_ERROR,
            category=OPENSPEC_CHANGE_FINDING_PROPOSAL,
            code=finding.code,
            message=finding.message,
        )
        for finding in findings
        if finding.category == OPENSPEC_ROUTING_FINDING_GOVERNANCE
    )


def _relative_path_under_folder(folder: Path, path: Path) -> str:
    return f'{relative_change_folder(folder)}/{normalize_slash_path(str(path.relative_to(folder)))}'
