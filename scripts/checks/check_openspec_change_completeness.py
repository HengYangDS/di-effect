"""Enforce OpenSpec change folder completeness.

Every active (non-archive) change folder under ``openspec/changes/`` must
contain at least ``.openspec.yaml``, ``proposal.md``, and ``tasks.md``.
When the change touches architecture, cross-package boundaries, or
control-plane surfaces, a ``design.md`` is also expected - but that rule
is advisory (warning) rather than blocking. The ``tasks.md`` status block
must stay synchronized with the checklist, and fully complete active
changes must be archived instead of remaining under ``openspec/changes/``.

Exit codes:
    0  all active changes are complete
    1  one or more active changes are missing required artifacts
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List
from typing import Tuple

from di_effect_stdlib.io.text import read_text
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
CHECKBOX_DONE_RE = re.compile(r'(?m)^- \[x\] ')
CHECKBOX_TOTAL_RE = re.compile(r'(?m)^- \[[ x]\] ')
PROGRESS_RE = re.compile(r'(?m)^- Progress: (?P<done>\d+)/(?P<total>\d+) completed\s*$')
STATE_RE = re.compile(r'(?m)^- State: (?P<state>[^\r\n]+)\s*$')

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
    if not _has_delta_specs(folder):
        errors.append(f'{rel}: missing required spec delta under specs/<domain>/spec.md')
    if not (folder / 'design.md').exists():
        warnings.append(f'{rel}: no design.md (advisory - required for cross-boundary changes)')
    errors.extend(_check_tasks_status(folder))
    return errors, warnings


def _has_delta_specs(folder: Path) -> bool:
    """Return whether the change folder contains at least one delta spec file."""
    specs_root = folder / 'specs'
    if not specs_root.is_dir():
        return False
    return any(path.is_file() for path in specs_root.rglob('spec.md'))


def _check_tasks_status(folder: Path) -> List[str]:
    """Check the active change task status block against checklist state."""
    tasks_path = folder / 'tasks.md'
    if not tasks_path.is_file():
        return []

    rel = normalize_slash_path(str(folder))
    text = read_text(tasks_path, encoding='utf-8-sig', errors='replace')
    checked = len(CHECKBOX_DONE_RE.findall(text))
    total = len(CHECKBOX_TOTAL_RE.findall(text))
    errors: List[str] = []

    if total == 0:
        errors.append(f'{rel}: tasks.md contains no checklist items')

    progress_match = PROGRESS_RE.search(text)
    if progress_match is None:
        errors.append(f'{rel}: tasks.md missing Progress status line')
    else:
        progress_done = int(progress_match.group('done'))
        progress_total = int(progress_match.group('total'))
        if progress_done != checked or progress_total != total:
            errors.append(
                f'{rel}: tasks.md progress {progress_done}/{progress_total} does not match checklist {checked}/{total}'
            )

    state_match = STATE_RE.search(text)
    if state_match is None:
        errors.append(f'{rel}: tasks.md missing State status line')
    elif state_match.group('state').strip().lower() == 'archived':
        errors.append(f'{rel}: active change tasks.md must not declare archived state')

    if total > 0 and checked == total:
        errors.append(
            f'{rel}: all tasks are complete; archive the change with `openspec archive {folder.name} --yes`'
        )

    return errors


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
            + ', one delta spec under specs/<domain>/spec.md, and a synchronized tasks.md status block.'
        )
        return 1

    emit_line(f'All {len(folders)} active change folder(s) are complete.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
