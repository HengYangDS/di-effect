"""Enforce OpenSpec change folder completeness.

Every active (non-archive) change folder under ``openspec/changes/`` must
contain at least ``.openspec.yaml``, ``proposal.md``, and ``tasks.md``.
When the change touches architecture, cross-package boundaries, or
control-plane surfaces, a ``design.md`` is also expected — but that rule
is advisory (warning) rather than blocking.

Exit codes:
    0  all active changes are complete
    1  one or more active changes are missing required artifacts
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Tuple

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.strings import normalize_slash_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

CHANGES_DIR = 'openspec/changes'
CONTROL_FILES = {'README.md', 'template.md'}
REQUIRED_ARTIFACTS = ('.openspec.yaml', 'proposal.md', 'tasks.md')

# ============================================================================
# Helpers
# ============================================================================


def _active_change_folders(root: Path) -> List[Path]:
    """Return all non-archive change folders (direct children only)."""
    changes_root = root / CHANGES_DIR
    if not changes_root.is_dir():
        return []
    folders: List[Path] = []
    for child in sorted(changes_root.iterdir()):
        if not child.is_dir():
            continue
        if child.name in ('archive',):
            continue
        folders.append(child)
    return folders


def _check_folder(folder: Path) -> Tuple[List[str], List[str]]:
    """Check a single change folder for required and advisory artifacts.

    Args:
        folder: Path to the change folder.

    Returns:
        Tuple of (errors, warnings).
    """
    rel = normalize_slash_path(str(folder))
    errors: List[str] = []
    warnings: List[str] = []
    for artifact in REQUIRED_ARTIFACTS:
        if not (folder / artifact).exists():
            errors.append(f'{rel}: missing required {artifact}')
    if not (folder / 'design.md').exists():
        warnings.append(f'{rel}: no design.md (advisory — required for cross-boundary changes)')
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
            + '.'
        )
        return 1

    emit_line(f'All {len(folders)} active change folder(s) are complete.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
