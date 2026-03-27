"""Shared OpenSpec change-folder audit helpers.

Responsibility: Audit active OpenSpec change folders against local contract and live-spec truth.
Usage: Import from repo-local checks, maintenance flows, and reporting helpers.
Boundary: Local filesystem inspection only; no subprocess or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.openspec_archive_outcome import build_archive_wrapper_command
from di_effect_tooling.repo.openspec_capability_profiles import live_capability_dirs
from di_effect_tooling.repo.openspec_change_contract import OpenSpecChangeContract
from di_effect_tooling.repo.openspec_change_contract import read_openspec_change_contract
from di_effect_tooling.repo.openspec_change_surface import active_change_dirs
from di_effect_tooling.repo.paths.strings import normalize_slash_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OpenSpecChangeAudit',
    'audit_active_change_folders',
    'audit_openspec_change_folder',
    'audit_required_change_scaffold',
]

# ============================================================================
# Types and Constants
# ============================================================================

_OPENSPEC_DIRNAME = 'openspec'
_CHANGES_DIRNAME = 'changes'


@frozen
class OpenSpecChangeAudit:
    """Audit result for one active OpenSpec change folder.

    Attributes:
        folder (Path): Active change folder path.
        contract (OpenSpecChangeContract): Shared change-folder contract.
        errors (Tuple[str, ...]): Blocking audit findings.
        warnings (Tuple[str, ...]): Advisory audit findings.
    """

    folder: Path
    contract: OpenSpecChangeContract
    errors: Tuple[str, ...] = ()
    warnings: Tuple[str, ...] = ()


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
    contract = read_openspec_change_contract(folder)
    return _required_contract_issues(contract)


def audit_openspec_change_folder(folder: Path) -> OpenSpecChangeAudit:
    """Audit one active change folder against repo-local OpenSpec governance.

    Args:
        folder (Path): Active change folder path.

    Returns:
        OpenSpecChangeAudit: Audit result for the folder.
    """
    contract = read_openspec_change_contract(folder)
    errors = list(_required_contract_issues(contract))
    errors.extend(_proposal_capability_issues(contract))
    errors.extend(_tasks_status_issues(contract))
    return OpenSpecChangeAudit(
        folder=folder,
        contract=contract,
        errors=tuple(errors),
        warnings=_advisory_warnings(contract),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _required_contract_issues(contract: OpenSpecChangeContract) -> Tuple[str, ...]:
    """Return required-artifact and delta-spec issues for one change contract.

    Args:
        contract (OpenSpecChangeContract): Shared change-folder contract.

    Returns:
        Tuple[str, ...]: Blocking findings.
    """
    rel = _relative_change_folder(contract.folder)
    issues: List[str] = []
    for artifact in contract.missing_required_artifacts:
        issues.append(f'{rel}: missing required {artifact}')
    if not contract.has_delta_specs:
        issues.append(f'{rel}: missing required spec delta under specs/<capability>/spec.md')
    return tuple(issues)


def _proposal_capability_issues(contract: OpenSpecChangeContract) -> Tuple[str, ...]:
    """Return proposal/live/delta consistency issues for one change contract.

    Args:
        contract (OpenSpecChangeContract): Shared change-folder contract.

    Returns:
        Tuple[str, ...]: Blocking findings.
    """
    folder = contract.folder
    rel = _relative_change_folder(folder)
    live_capabilities = set(_live_capability_names(_infer_repo_root(folder)))
    new_capabilities = set(contract.new_capabilities)
    modified_capabilities = set(contract.modified_capabilities)
    delta_capabilities = set(contract.delta_capabilities)
    issues = [f'{rel}: {issue}' for issue in contract.proposal_contract.issues]

    for capability in sorted(new_capabilities):
        if capability in live_capabilities:
            issues.append(f'{rel}: proposal marks existing capability `{capability}` as new')
    for capability in sorted(modified_capabilities):
        if capability not in live_capabilities:
            issues.append(f'{rel}: proposal marks unknown capability `{capability}` as modified')

    declared_capabilities = new_capabilities | modified_capabilities
    for capability in sorted(delta_capabilities - declared_capabilities):
        issues.append(f'{rel}: delta capability `{capability}` is not declared in proposal.md')
    for capability in sorted(declared_capabilities - delta_capabilities):
        issues.append(
            f'{rel}: proposal capability `{capability}` has no matching delta spec folder'
        )

    if new_capabilities and not (folder / 'design.md').is_file():
        issues.append(
            f'{rel}: design.md is required when introducing new capabilities '
            f'({", ".join(sorted(new_capabilities))})'
        )

    return tuple(issues)


def _tasks_status_issues(contract: OpenSpecChangeContract) -> Tuple[str, ...]:
    """Return tasks status block issues for one change contract.

    Args:
        contract (OpenSpecChangeContract): Shared change-folder contract.

    Returns:
        Tuple[str, ...]: Blocking findings.
    """
    if not contract.tasks_status.exists:
        return ()

    rel = _relative_change_folder(contract.folder)
    status = contract.tasks_status
    issues: List[str] = []

    if not status.has_checklist:
        issues.append(f'{rel}: tasks.md contains no checklist items')

    if not status.has_progress:
        issues.append(f'{rel}: tasks.md missing Progress status line')
    elif not status.progress_matches_checklist:
        issues.append(
            f'{rel}: tasks.md progress {status.progress_done}/{status.progress_total} '
            f'does not match checklist {status.checked_count}/{status.total_count}'
        )

    if status.state is None:
        issues.append(f'{rel}: tasks.md missing State status line')
    elif status.is_archived:
        issues.append(f'{rel}: active change tasks.md must not declare archived state')

    if status.checklist_is_complete:
        archive_command = build_archive_wrapper_command(contract.folder.name, yes=True)
        issues.append(
            f'{rel}: all tasks are complete; archive the change with '
            f'`{archive_command}` '
            '(wraps official `openspec archive`; add `--skip-specs` only when live specs are already synced or spec updates are not required)'
        )

    return tuple(issues)


def _advisory_warnings(contract: OpenSpecChangeContract) -> Tuple[str, ...]:
    """Return advisory warnings for one active change folder.

    Args:
        contract (OpenSpecChangeContract): Shared change-folder contract.

    Returns:
        Tuple[str, ...]: Advisory findings.
    """
    if (contract.folder / 'design.md').exists() or contract.new_capabilities:
        return ()
    rel = _relative_change_folder(contract.folder)
    return (f'{rel}: no design.md (advisory - required for cross-boundary changes)',)


def _infer_repo_root(folder: Path) -> Path:
    """Infer repository root from a real or test change folder path.

    Args:
        folder (Path): Active change folder path.

    Returns:
        Path: Repository root candidate.
    """
    if folder.parent.name == _CHANGES_DIRNAME and folder.parent.parent.name == _OPENSPEC_DIRNAME:
        return folder.parent.parent.parent
    return folder.parent


def _live_capability_names(root: Path) -> Tuple[str, ...]:
    """Return live capability names that publish canonical spec files.

    Args:
        root (Path): Repository root.

    Returns:
        Tuple[str, ...]: Sorted live capability names.
    """
    return tuple(capability_dir.name for capability_dir in live_capability_dirs(root))


def _relative_change_folder(folder: Path) -> str:
    """Return one stable slash-normalized change folder path.

    Args:
        folder (Path): Active change folder path.

    Returns:
        str: Slash-normalized folder path.
    """
    return normalize_slash_path(str(folder))
