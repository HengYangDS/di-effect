"""Shared OpenSpec change-folder audit helpers.

Responsibility: Audit active OpenSpec change folders against local contract and live-spec truth.
Usage: Import from repo-local checks, maintenance flows, and reporting helpers.
Boundary: Local filesystem inspection only; no subprocess or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.openspec_archive_outcome import build_archive_wrapper_command
from di_effect_tooling.repo.openspec_capability_profiles import live_capability_dirs
from di_effect_tooling.repo.openspec_change_contract import OpenSpecChangeContract
from di_effect_tooling.repo.openspec_change_contract import read_openspec_change_contract
from di_effect_tooling.repo.openspec_change_findings import OPENSPEC_CHANGE_FINDING_ADVISORY
from di_effect_tooling.repo.openspec_change_findings import OPENSPEC_CHANGE_FINDING_ERROR
from di_effect_tooling.repo.openspec_change_findings import OPENSPEC_CHANGE_FINDING_PROPOSAL
from di_effect_tooling.repo.openspec_change_findings import OPENSPEC_CHANGE_FINDING_REQUIRED
from di_effect_tooling.repo.openspec_change_findings import OPENSPEC_CHANGE_FINDING_TASKS
from di_effect_tooling.repo.openspec_change_findings import OPENSPEC_CHANGE_FINDING_WARNING
from di_effect_tooling.repo.openspec_change_findings import OpenSpecChangeFinding
from di_effect_tooling.repo.openspec_change_findings import relative_change_folder
from di_effect_tooling.repo.openspec_change_findings import render_change_findings
from di_effect_tooling.repo.openspec_change_surface import active_change_dirs
from di_effect_tooling.repo.openspec_change_surface import infer_repo_root_from_change_dir

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OpenSpecChangeAudit',
    'audit_active_change_folders',
    'audit_openspec_change_contract',
    'audit_openspec_change_folder',
    'audit_required_change_scaffold',
    'audit_required_change_scaffold_findings',
]

# ============================================================================
# Types and Constants
# ============================================================================


@frozen
class OpenSpecChangeAudit:
    """Audit result for one active OpenSpec change folder.

    Attributes:
        folder (Path): Active change folder path.
        contract (OpenSpecChangeContract): Shared change-folder contract.
        findings (Tuple[OpenSpecChangeFinding, ...]): Audit findings in stable order.
    """

    folder: Path
    contract: OpenSpecChangeContract
    findings: Tuple[OpenSpecChangeFinding, ...] = ()

    @property
    def relative_folder(self) -> str:
        """Return the slash-normalized folder path for this audit.

        Returns:
            str: Computed result.
        """
        return relative_change_folder(self.folder)

    @property
    def error_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return blocking findings for this change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return tuple(finding for finding in self.findings if finding.is_blocking)

    @property
    def warning_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return advisory findings for this change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return tuple(finding for finding in self.findings if not finding.is_blocking)

    @property
    def required_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return required-scaffold findings for this change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return _findings_in_category(self.findings, OPENSPEC_CHANGE_FINDING_REQUIRED)

    @property
    def proposal_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return proposal/delta consistency findings for this change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return _findings_in_category(self.findings, OPENSPEC_CHANGE_FINDING_PROPOSAL)

    @property
    def tasks_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return tasks status findings for this change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return _findings_in_category(self.findings, OPENSPEC_CHANGE_FINDING_TASKS)

    @property
    def advisory_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return advisory findings for this change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return _findings_in_category(self.findings, OPENSPEC_CHANGE_FINDING_ADVISORY)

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


def audit_active_change_folders(root: Path) -> Tuple[OpenSpecChangeAudit, ...]:
    """Return audit results for all active change folders.

    Args:
        root (Path): Repository root.

    Returns:
        Tuple[OpenSpecChangeAudit, ...]: Audit results ordered by folder path.
    """
    return tuple(audit_openspec_change_folder(folder) for folder in active_change_dirs(root))


def audit_required_change_scaffold(folder: Path) -> Tuple[str, ...]:
    """Return required scaffold issues for one active change folder.

    Args:
        folder (Path): Active change folder path.

    Returns:
        Tuple[str, ...]: Missing required artifact and delta-spec findings.
    """
    return render_change_findings(audit_required_change_scaffold_findings(folder))


def audit_required_change_scaffold_findings(folder: Path) -> Tuple[OpenSpecChangeFinding, ...]:
    """Return required scaffold findings for one active change folder.

    Args:
        folder (Path): Active change folder path.

    Returns:
        Tuple[OpenSpecChangeFinding, ...]: Missing required artifact and delta-spec findings.
    """
    return _required_contract_findings(read_openspec_change_contract(folder))


def audit_openspec_change_contract(contract: OpenSpecChangeContract) -> OpenSpecChangeAudit:
    """Audit one shared change contract against repo-local OpenSpec governance.

    Args:
        contract (OpenSpecChangeContract): Shared change-folder contract.

    Returns:
        OpenSpecChangeAudit: Audit result for the contract.
    """
    findings = []
    findings.extend(_required_contract_findings(contract))
    findings.extend(_proposal_capability_findings(contract))
    findings.extend(_tasks_status_findings(contract))
    findings.extend(_advisory_findings(contract))
    return OpenSpecChangeAudit(
        folder=contract.folder,
        contract=contract,
        findings=tuple(findings),
    )


def audit_openspec_change_folder(folder: Path) -> OpenSpecChangeAudit:
    """Audit one active change folder against repo-local OpenSpec governance.

    Args:
        folder (Path): Active change folder path.

    Returns:
        OpenSpecChangeAudit: Audit result for the folder.
    """
    contract = read_openspec_change_contract(folder)
    return audit_openspec_change_contract(contract)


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
) -> Tuple[OpenSpecChangeFinding, ...]:
    """Return proposal/live/delta consistency findings for one change contract.

    Args:
        contract (OpenSpecChangeContract): Shared change-folder contract.

    Returns:
        Tuple[OpenSpecChangeFinding, ...]: Blocking findings.
    """
    folder = contract.folder
    rel = relative_change_folder(folder)
    live_capabilities = set(_live_capability_names(infer_repo_root_from_change_dir(folder)))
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

    for capability in sorted(new_capabilities):
        if capability in live_capabilities:
            findings.append(
                OpenSpecChangeFinding(
                    relative_folder=rel,
                    severity=OPENSPEC_CHANGE_FINDING_ERROR,
                    category=OPENSPEC_CHANGE_FINDING_PROPOSAL,
                    code='existing_capability_marked_new',
                    message='proposal marks existing capability `{0}` as new'.format(capability),
                )
            )
    for capability in sorted(modified_capabilities):
        if capability not in live_capabilities:
            findings.append(
                OpenSpecChangeFinding(
                    relative_folder=rel,
                    severity=OPENSPEC_CHANGE_FINDING_ERROR,
                    category=OPENSPEC_CHANGE_FINDING_PROPOSAL,
                    code='unknown_capability_marked_modified',
                    message='proposal marks unknown capability `{0}` as modified'.format(
                        capability
                    ),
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


def _advisory_findings(contract: OpenSpecChangeContract) -> Tuple[OpenSpecChangeFinding, ...]:
    """Return advisory findings for one active change folder.

    Args:
        contract (OpenSpecChangeContract): Shared change-folder contract.

    Returns:
        Tuple[OpenSpecChangeFinding, ...]: Advisory findings.
    """
    if (contract.folder / 'design.md').exists() or contract.new_capabilities:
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


def _live_capability_names(root: Path) -> Tuple[str, ...]:
    """Return live capability names that publish canonical spec files.

    Args:
        root (Path): Repository root.

    Returns:
        Tuple[str, ...]: Sorted live capability names.
    """
    return tuple(capability_dir.name for capability_dir in live_capability_dirs(root))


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
