"""Enforce OpenSpec active change completeness and proposal-capability consistency."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Tuple

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.openspec_change_audit import audit_active_change_folders
from di_effect_tooling.repo.openspec_change_audit import audit_openspec_change_folder
from di_effect_tooling.repo.openspec_change_contract import REQUIRED_ACTIVE_CHANGE_ARTIFACTS
from di_effect_tooling.repo.openspec_change_surface import active_change_dirs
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


def _check_folder(folder: Path) -> Tuple[List[str], List[str]]:
    """Check a single change folder for required and advisory artifacts."""
    audit = audit_openspec_change_folder(folder)
    return list(audit.errors), list(audit.warnings)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    root = repo_root()
    audits = audit_active_change_folders(root)

    if not audits:
        emit_line('No active change folders found.')
        return 0

    all_errors: List[str] = []
    all_warnings: List[str] = []

    for audit in audits:
        all_errors.extend(audit.errors)
        all_warnings.extend(audit.warnings)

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

    emit_line(f'All {len(audits)} active change folder(s) are complete.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
