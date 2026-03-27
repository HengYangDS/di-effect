"""Enforce OpenSpec active change completeness and proposal-capability consistency."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Set
from typing import Tuple

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.openspec_archive_outcome import build_archive_wrapper_command
from di_effect_tooling.repo.openspec_change_contract import REQUIRED_ACTIVE_CHANGE_ARTIFACTS
from di_effect_tooling.repo.openspec_change_contract import OpenSpecChangeContract
from di_effect_tooling.repo.openspec_change_contract import read_openspec_change_contract
from di_effect_tooling.repo.openspec_change_surface import active_change_dirs
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

CHANGES_DIR = 'openspec/changes'
REQUIRED_ARTIFACTS = REQUIRED_ACTIVE_CHANGE_ARTIFACTS

# ============================================================================
# Helpers
# ============================================================================


def _active_change_folders(root: Path) -> List[Path]:
    """Return all non-archive change folders (direct children only)."""
    return list(active_change_dirs(root))


def _infer_repo_root(folder: Path) -> Path:
    """Infer repo root from a real or test change folder path."""
    if folder.parent.name == 'changes' and folder.parent.parent.name == 'openspec':
        return folder.parent.parent.parent
    return folder.parent


def _existing_capabilities(root: Path) -> Set[str]:
    """Return live capability names under ``openspec/specs/``."""
    specs_root = root / 'openspec' / 'specs'
    if not specs_root.is_dir():
        return set()
    capabilities: Set[str] = set()
    for child in specs_root.iterdir():
        if not child.is_dir():
            continue
        if (child / 'spec.md').is_file():
            capabilities.add(child.name)
    return capabilities


def _check_proposal_capabilities(
    contract: OpenSpecChangeContract,
) -> List[str]:
    """Check proposal capability declarations against delta folders and live specs."""
    folder = contract.folder
    rel = normalize_slash_path(str(folder))
    root = _infer_repo_root(folder)
    live_capabilities = _existing_capabilities(root)
    new_capabilities = set(contract.new_capabilities)
    modified_capabilities = set(contract.modified_capabilities)
    errors = [f'{rel}: {issue}' for issue in contract.proposal_contract.issues]
    delta_capabilities = set(contract.delta_capabilities)

    for capability in sorted(new_capabilities):
        if capability in live_capabilities:
            errors.append(f'{rel}: proposal marks existing capability `{capability}` as new')
    for capability in sorted(modified_capabilities):
        if capability not in live_capabilities:
            errors.append(f'{rel}: proposal marks unknown capability `{capability}` as modified')

    declared = new_capabilities | modified_capabilities
    for capability in sorted(delta_capabilities - declared):
        errors.append(f'{rel}: delta capability `{capability}` is not declared in proposal.md')
    for capability in sorted(declared - delta_capabilities):
        errors.append(
            f'{rel}: proposal capability `{capability}` has no matching delta spec folder'
        )

    if new_capabilities and not (folder / 'design.md').is_file():
        errors.append(
            f'{rel}: design.md is required when introducing new capabilities '
            f'({", ".join(sorted(new_capabilities))})'
        )

    return errors


def _check_tasks_status(contract: OpenSpecChangeContract) -> List[str]:
    """Check the active change task status block against checklist state."""
    if not contract.tasks_status.exists:
        return []

    folder = contract.folder
    rel = normalize_slash_path(str(folder))
    status = contract.tasks_status
    errors: List[str] = []

    if not status.has_checklist:
        errors.append(f'{rel}: tasks.md contains no checklist items')

    if not status.has_progress:
        errors.append(f'{rel}: tasks.md missing Progress status line')
    elif not status.progress_matches_checklist:
        errors.append(
            f'{rel}: tasks.md progress {status.progress_done}/{status.progress_total} '
            f'does not match checklist {status.checked_count}/{status.total_count}'
        )

    if status.state is None:
        errors.append(f'{rel}: tasks.md missing State status line')
    elif status.is_archived:
        errors.append(f'{rel}: active change tasks.md must not declare archived state')

    if status.checklist_is_complete:
        archive_command = build_archive_wrapper_command(folder.name, yes=True)
        errors.append(
            f'{rel}: all tasks are complete; archive the change with '
            f'`{archive_command}` '
            '(wraps official `openspec archive`; add `--skip-specs` only when live specs are already synced or spec updates are not required)'
        )

    return errors


def _check_folder(folder: Path) -> Tuple[List[str], List[str]]:
    """Check a single change folder for required and advisory artifacts."""
    rel = normalize_slash_path(str(folder))
    errors: List[str] = []
    warnings: List[str] = []
    contract = read_openspec_change_contract(folder)
    for artifact in contract.missing_required_artifacts:
        errors.append(f'{rel}: missing required {artifact}')
    if not contract.has_delta_specs:
        errors.append(f'{rel}: missing required spec delta under specs/<capability>/spec.md')
    errors.extend(_check_proposal_capabilities(contract))
    if not (folder / 'design.md').exists() and not contract.new_capabilities:
        warnings.append(f'{rel}: no design.md (advisory - required for cross-boundary changes)')
    errors.extend(_check_tasks_status(contract))
    return errors, warnings


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    folders = _active_change_folders(root)

    if not folders:
        emit_line('No active change folders found.')
        return 0

    all_errors: List[str] = []
    all_warnings: List[str] = []

    for folder in folders:
        errors, warnings = _check_folder(folder)
        all_errors.extend(errors)
        all_warnings.extend(warnings)

    for warning in all_warnings:
        emit_line(f'[WARN] {warning}')

    if all_errors:
        emit_line('')
        emit_line('OpenSpec change completeness check FAILED.')
        for error in all_errors:
            emit_line(f'  - {error}')
        emit_line('')
        emit_line(
            'Each active change folder must contain at least: '
            + ', '.join(REQUIRED_ARTIFACTS)
            + ', one delta spec under specs/<capability>/spec.md, a valid proposal capability contract, '
            'optional dynamic facet metadata that matches the tracked registry, and a synchronized tasks.md status block.'
        )
        return 1

    emit_line(f'All {len(folders)} active change folder(s) are complete.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
