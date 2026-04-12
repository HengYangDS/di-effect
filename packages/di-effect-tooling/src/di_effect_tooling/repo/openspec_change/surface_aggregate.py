"""Shared OpenSpec single-change surface aggregate helpers.

Responsibility: Combine one active change surface into one SSOT aggregate.
Usage: Import from change audits and other single-change OpenSpec flows.
Boundary: Delegate filesystem inspection to contract, routing, and spec-path helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.openspec_archive_outcome import build_archive_wrapper_command
from di_effect_tooling.repo.openspec_change.contract import OpenSpecChangeContract
from di_effect_tooling.repo.openspec_change.contract import read_openspec_change_contract
from di_effect_tooling.repo.openspec_change.findings import OPENSPEC_CHANGE_FINDING_ADVISORY
from di_effect_tooling.repo.openspec_change.findings import OPENSPEC_CHANGE_FINDING_ERROR
from di_effect_tooling.repo.openspec_change.findings import OPENSPEC_CHANGE_FINDING_PROPOSAL
from di_effect_tooling.repo.openspec_change.findings import OPENSPEC_CHANGE_FINDING_REQUIRED
from di_effect_tooling.repo.openspec_change.findings import OPENSPEC_CHANGE_FINDING_TASKS
from di_effect_tooling.repo.openspec_change.findings import OPENSPEC_CHANGE_FINDING_WARNING
from di_effect_tooling.repo.openspec_change.findings import OpenSpecChangeFinding
from di_effect_tooling.repo.openspec_change.findings import relative_change_folder
from di_effect_tooling.repo.openspec_change.findings import render_change_findings
from di_effect_tooling.repo.openspec_change.routing import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change.routing_surface import OpenSpecChangeRoutingSurface
from di_effect_tooling.repo.openspec_change.routing_surface import build_change_routing_surface
from di_effect_tooling.repo.openspec_change.routing_surface import (
    read_change_routing_surface_for_change_folder,
)
from di_effect_tooling.repo.openspec_change.surface import infer_repo_root_from_change_dir
from di_effect_tooling.repo.openspec_routing_findings import OPENSPEC_ROUTING_FINDING_GOVERNANCE
from di_effect_tooling.repo.openspec_routing_findings import OpenSpecRoutingFinding
from di_effect_tooling.repo.openspec_spec.findings import OpenSpecSpecFinding
from di_effect_tooling.repo.openspec_spec.path_audit import OpenSpecSpecPathAudit
from di_effect_tooling.repo.openspec_spec.path_audit import audit_openspec_markdown_path
from di_effect_tooling.repo.paths.strings import normalize_slash_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OpenSpecChangeSurfaceAggregate',
    'build_change_surface_aggregate',
    'read_change_surface_aggregate',
]

# ============================================================================
# Types and Constants
# ============================================================================


@frozen
class OpenSpecChangeSurfaceAggregate:
    """Aggregated active OpenSpec single-change surface.

    Attributes:
        contract (OpenSpecChangeContract): Shared change-folder contract.
        routing_surface (OpenSpecChangeRoutingSurface): Routed proposal surface for the same
            change folder.
        delta_spec_audits (Tuple[OpenSpecSpecPathAudit, ...]): Owned delta-spec audits for the
            same change.
        findings (Tuple[OpenSpecChangeFinding, ...]): Change-governance findings in stable order.
    """

    contract: OpenSpecChangeContract
    routing_surface: OpenSpecChangeRoutingSurface = OpenSpecChangeRoutingSurface()
    delta_spec_audits: Tuple[OpenSpecSpecPathAudit, ...] = ()
    findings: Tuple[OpenSpecChangeFinding, ...] = ()

    @property
    def folder(self) -> Path:
        """Return the active change folder path.

        Returns:
            Path: Computed result.
        """
        return self.contract.folder

    @property
    def relative_folder(self) -> str:
        """Return the slash-normalized active change folder path.

        Returns:
            str: Computed result.
        """
        return relative_change_folder(self.folder)

    @property
    def error_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return blocking findings for the change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return tuple(finding for finding in self.findings if finding.is_blocking)

    @property
    def warning_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return advisory findings for the change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return tuple(finding for finding in self.findings if not finding.is_blocking)

    @property
    def required_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return required-scaffold findings for the change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return _findings_in_category(self.findings, OPENSPEC_CHANGE_FINDING_REQUIRED)

    @property
    def proposal_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return proposal consistency findings for the change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return _findings_in_category(self.findings, OPENSPEC_CHANGE_FINDING_PROPOSAL)

    @property
    def tasks_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return tasks status findings for the change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return _findings_in_category(self.findings, OPENSPEC_CHANGE_FINDING_TASKS)

    @property
    def advisory_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return advisory findings for the change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return _findings_in_category(self.findings, OPENSPEC_CHANGE_FINDING_ADVISORY)

    @property
    def routing_entries(self) -> Tuple[ChangeRoutingEntry, ...]:
        """Return routed proposal entries owned by the change.

        Returns:
            Tuple[ChangeRoutingEntry, ...]: Computed result.
        """
        return self.routing_surface.entries

    @property
    def routing_governance_findings(self) -> Tuple[OpenSpecRoutingFinding, ...]:
        """Return gate-grade routing governance findings for the change.

        Returns:
            Tuple[OpenSpecRoutingFinding, ...]: Computed result.
        """
        return self.routing_surface.governance_findings

    @property
    def routing_findings(self) -> Tuple[OpenSpecRoutingFinding, ...]:
        """Return typed routing diagnostics for the change.

        Returns:
            Tuple[OpenSpecRoutingFinding, ...]: Computed result.
        """
        return self.routing_surface.findings

    @property
    def delta_spec_findings(self) -> Tuple[OpenSpecSpecFinding, ...]:
        """Return flattened delta-spec findings owned by the change.

        Returns:
            Tuple[OpenSpecSpecFinding, ...]: Computed result.
        """
        findings = []
        for audit in self.delta_spec_audits:
            findings.extend(audit.findings)
        return tuple(findings)

    @property
    def errors(self) -> Tuple[str, ...]:
        """Return blocking finding lines for compatibility callers.

        Returns:
            Tuple[str, ...]: Computed result.
        """
        return render_change_findings(self.error_findings)

    @property
    def warnings(self) -> Tuple[str, ...]:
        """Return advisory finding lines for compatibility callers.

        Returns:
            Tuple[str, ...]: Computed result.
        """
        return render_change_findings(self.warning_findings)


# ============================================================================
# Public API
# ============================================================================


def build_change_surface_aggregate(
    contract: OpenSpecChangeContract,
    *,
    routing_surface: Optional[OpenSpecChangeRoutingSurface] = None,
    routing_entries: Optional[Tuple[ChangeRoutingEntry, ...]] = None,
    delta_spec_audits: Tuple[OpenSpecSpecPathAudit, ...] = (),
) -> OpenSpecChangeSurfaceAggregate:
    """Return one surface aggregate for an active OpenSpec change contract.

    Args:
        contract (OpenSpecChangeContract): Shared change-folder contract.
        routing_surface (Optional[OpenSpecChangeRoutingSurface]): Optional preloaded routing
            surface for the same change contract.
        routing_entries (Optional[Tuple[ChangeRoutingEntry, ...]]): Optional preloaded routing
            entries for the same change contract.
        delta_spec_audits (Tuple[OpenSpecSpecPathAudit, ...]): Optional preloaded delta-spec
            audits for the same change contract.

    Returns:
        OpenSpecChangeSurfaceAggregate: Computed result.
    """
    resolved_routing_surface = _resolve_routing_surface(
        contract.folder,
        routing_surface=routing_surface,
        routing_entries=routing_entries,
    )
    findings = []
    findings.extend(_required_contract_findings(contract))
    findings.extend(
        _proposal_capability_findings(
            contract,
            routing_surface=resolved_routing_surface,
        )
    )
    findings.extend(_tasks_status_findings(contract))
    findings.extend(_advisory_findings(contract, routing_surface=resolved_routing_surface))
    return OpenSpecChangeSurfaceAggregate(
        contract=contract,
        routing_surface=resolved_routing_surface,
        delta_spec_audits=delta_spec_audits,
        findings=tuple(findings),
    )


def read_change_surface_aggregate(folder: Path) -> OpenSpecChangeSurfaceAggregate:
    """Return one surface aggregate for an active OpenSpec change folder.

    Args:
        folder (Path): Active change folder path.

    Returns:
        OpenSpecChangeSurfaceAggregate: Computed result.
    """
    contract = read_openspec_change_contract(folder)
    root = infer_repo_root_from_change_dir(folder)
    return build_change_surface_aggregate(
        contract,
        routing_surface=read_change_routing_surface_for_change_folder(folder),
        delta_spec_audits=tuple(
            audit_openspec_markdown_path(root, _relative_path_under_folder(folder, path))
            for path in contract.delta_spec_paths
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _required_contract_findings(
    contract: OpenSpecChangeContract,
) -> Tuple[OpenSpecChangeFinding, ...]:
    """Return required-artifact and delta-spec findings for one change contract.

    Args:
        contract (OpenSpecChangeContract): Shared change-folder contract.

    Returns:
        Tuple[OpenSpecChangeFinding, ...]: Blocking findings.
    """
    rel = relative_change_folder(contract.folder)
    findings = []
    for artifact in contract.missing_required_artifacts:
        findings.append(
            OpenSpecChangeFinding(
                relative_folder=rel,
                severity=OPENSPEC_CHANGE_FINDING_ERROR,
                category=OPENSPEC_CHANGE_FINDING_REQUIRED,
                code='missing_required_artifact',
                message='missing required {0}'.format(artifact),
            )
        )
    if not contract.has_delta_specs:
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


def _proposal_capability_findings(
    contract: OpenSpecChangeContract,
    *,
    routing_surface: Optional[OpenSpecChangeRoutingSurface] = None,
    routing_entries: Optional[Tuple[ChangeRoutingEntry, ...]] = None,
) -> Tuple[OpenSpecChangeFinding, ...]:
    """Return proposal/live/delta consistency findings for one change contract.

    Args:
        contract (OpenSpecChangeContract): Shared change-folder contract.
        routing_surface (Optional[OpenSpecChangeRoutingSurface]): Optional preloaded routing
            surface for the same change contract.
        routing_entries (Optional[Tuple[ChangeRoutingEntry, ...]]): Optional preloaded routing
            entries for the same change contract.

    Returns:
        Tuple[OpenSpecChangeFinding, ...]: Blocking findings.
    """
    folder = contract.folder
    rel = relative_change_folder(folder)
    resolved_routing_surface = _resolve_routing_surface(
        folder,
        routing_surface=routing_surface,
        routing_entries=routing_entries,
    )
    new_capabilities = set(contract.new_capabilities)
    modified_capabilities = set(contract.modified_capabilities)
    delta_capabilities = set(contract.delta_capabilities)
    findings = [
        OpenSpecChangeFinding(
            relative_folder=rel,
            severity=OPENSPEC_CHANGE_FINDING_ERROR,
            category=OPENSPEC_CHANGE_FINDING_PROPOSAL,
            code='proposal_contract_issue',
            message=issue,
        )
        for issue in contract.proposal_contract.issues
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
                message='delta capability `{0}` is not declared in proposal.md'.format(capability),
            )
        )
    for capability in sorted(declared_capabilities - delta_capabilities):
        findings.append(
            OpenSpecChangeFinding(
                relative_folder=rel,
                severity=OPENSPEC_CHANGE_FINDING_ERROR,
                category=OPENSPEC_CHANGE_FINDING_PROPOSAL,
                code='missing_delta_for_declared_capability',
                message='proposal capability `{0}` has no matching delta spec folder'.format(
                    capability
                ),
            )
        )

    if new_capabilities and not (folder / 'design.md').is_file():
        findings.append(
            OpenSpecChangeFinding(
                relative_folder=rel,
                severity=OPENSPEC_CHANGE_FINDING_ERROR,
                category=OPENSPEC_CHANGE_FINDING_PROPOSAL,
                code='missing_design_for_new_capabilities',
                message='design.md is required when introducing new capabilities ({0})'.format(
                    ', '.join(sorted(new_capabilities))
                ),
            )
        )

    extract_capabilities = _extract_capabilities_requiring_design(
        contract,
        routing_surface=resolved_routing_surface,
    )
    if extract_capabilities and not (folder / 'design.md').is_file():
        findings.append(
            OpenSpecChangeFinding(
                relative_folder=rel,
                severity=OPENSPEC_CHANGE_FINDING_ERROR,
                category=OPENSPEC_CHANGE_FINDING_PROPOSAL,
                code='missing_design_for_extract_transition',
                message='design.md is required when proposal declares `reuse=extract` ({0})'.format(
                    ', '.join(extract_capabilities)
                ),
            )
        )

    return tuple(findings)


def _tasks_status_findings(contract: OpenSpecChangeContract) -> Tuple[OpenSpecChangeFinding, ...]:
    """Return tasks status block findings for one change contract.

    Args:
        contract (OpenSpecChangeContract): Shared change-folder contract.

    Returns:
        Tuple[OpenSpecChangeFinding, ...]: Blocking findings.
    """
    if not contract.tasks_status.exists:
        return ()

    rel = relative_change_folder(contract.folder)
    status = contract.tasks_status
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
                message=(
                    'tasks.md progress {0}/{1} does not match checklist {2}/{3}'.format(
                        status.progress_done,
                        status.progress_total,
                        status.checked_count,
                        status.total_count,
                    )
                ),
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
        archive_command = build_archive_wrapper_command(contract.folder.name, yes=True)
        findings.append(
            OpenSpecChangeFinding(
                relative_folder=rel,
                severity=OPENSPEC_CHANGE_FINDING_ERROR,
                category=OPENSPEC_CHANGE_FINDING_TASKS,
                code='tasks_complete_archive_required',
                message=(
                    'all tasks are complete; archive the change with '
                    '`{0}` (wraps official `openspec archive`; add `--skip-specs` only when '
                    'live specs are already synced or spec updates are not required)'.format(
                        archive_command
                    )
                ),
            )
        )

    return tuple(findings)


def _advisory_findings(
    contract: OpenSpecChangeContract,
    *,
    routing_surface: Optional[OpenSpecChangeRoutingSurface] = None,
    routing_entries: Optional[Tuple[ChangeRoutingEntry, ...]] = None,
) -> Tuple[OpenSpecChangeFinding, ...]:
    """Return advisory findings for one active change folder.

    Args:
        contract (OpenSpecChangeContract): Shared change-folder contract.
        routing_surface (Optional[OpenSpecChangeRoutingSurface]): Optional preloaded routing
            surface for the same change contract.
        routing_entries (Optional[Tuple[ChangeRoutingEntry, ...]]): Optional preloaded routing
            entries for the same change contract.

    Returns:
        Tuple[OpenSpecChangeFinding, ...]: Advisory findings.
    """
    if (contract.folder / 'design.md').exists() or contract.new_capabilities:
        return ()
    if _extract_capabilities_requiring_design(
        contract,
        routing_surface=routing_surface,
        routing_entries=routing_entries,
    ):
        return ()
    return (
        OpenSpecChangeFinding(
            relative_folder=relative_change_folder(contract.folder),
            severity=OPENSPEC_CHANGE_FINDING_WARNING,
            category=OPENSPEC_CHANGE_FINDING_ADVISORY,
            code='missing_design_advisory',
            message='no design.md (advisory - required for cross-boundary changes)',
        ),
    )


def _extract_capabilities_requiring_design(
    contract: OpenSpecChangeContract,
    *,
    routing_surface: Optional[OpenSpecChangeRoutingSurface] = None,
    routing_entries: Optional[Tuple[ChangeRoutingEntry, ...]] = None,
) -> Tuple[str, ...]:
    """Return declared capabilities that use `reuse=extract` outside new-capability promotion."""
    resolved_routing_surface = _resolve_routing_surface(
        contract.folder,
        routing_surface=routing_surface,
        routing_entries=routing_entries,
    )
    new_capabilities = set(contract.new_capabilities)
    extract_capabilities = sorted(
        {
            entry.capability
            for entry in resolved_routing_surface.entries
            if entry.reuse == 'extract' and entry.capability not in new_capabilities
        }
    )
    return tuple(extract_capabilities)


def _change_findings_from_routing_governance(
    findings: Tuple[OpenSpecRoutingFinding, ...],
    *,
    relative_folder: str,
) -> Tuple[OpenSpecChangeFinding, ...]:
    """Return proposal findings projected from routing governance findings.

    Args:
        findings (Tuple[OpenSpecRoutingFinding, ...]): Routing governance findings for one change.
        relative_folder (str): Slash-normalized change folder path.

    Returns:
        Tuple[OpenSpecChangeFinding, ...]: Blocking proposal findings derived from route governance.
    """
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


def _resolve_routing_surface(
    folder: Path,
    *,
    routing_surface: Optional[OpenSpecChangeRoutingSurface] = None,
    routing_entries: Optional[Tuple[ChangeRoutingEntry, ...]] = None,
) -> OpenSpecChangeRoutingSurface:
    """Return one resolved routing surface for a tracked change folder.

    Args:
        folder (Path): Active change folder path.
        routing_surface (Optional[OpenSpecChangeRoutingSurface]): Optional preloaded routing
            surface for the folder.
        routing_entries (Optional[Tuple[ChangeRoutingEntry, ...]]): Optional preloaded routing
            entries for the folder.

    Returns:
        OpenSpecChangeRoutingSurface: Resolved routing surface for the folder.
    """
    if routing_surface is not None:
        return routing_surface
    if routing_entries is not None:
        return build_change_routing_surface(routing_entries)
    return read_change_routing_surface_for_change_folder(folder)


def _findings_in_category(
    findings: Tuple[OpenSpecChangeFinding, ...],
    category: str,
) -> Tuple[OpenSpecChangeFinding, ...]:
    """Return findings in one stable category.

    Args:
        findings (Tuple[OpenSpecChangeFinding, ...]): Candidate findings.
        category (str): Finding category to keep.

    Returns:
        Tuple[OpenSpecChangeFinding, ...]: Filtered findings.
    """
    return tuple(finding for finding in findings if finding.category == category)


def _relative_path_under_folder(folder: Path, path: Path) -> str:
    """Return one repo-relative slash-normalized child path under an active change folder.

    Args:
        folder (Path): Active change folder path.
        path (Path): Child path under the change folder.

    Returns:
        str: Repo-relative slash-normalized path.
    """
    return '{0}/{1}'.format(
        relative_change_folder(folder),
        normalize_slash_path(str(path.relative_to(folder))),
    )
