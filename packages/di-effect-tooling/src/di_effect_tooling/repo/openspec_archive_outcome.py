"""Shared OpenSpec archive outcome parsing and verification helpers.

Responsibility: Parse official archive output and verify repo-local archive postconditions.
Usage: Import from maintenance wrappers that orchestrate `openspec archive`.
Boundary: Local filesystem inspection and pure string/path logic only.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo._openspec_archive_common import OPENSPEC_ARCHIVE_ROOT
from di_effect_tooling.repo.openspec_archive_inventory import collect_canonical_archive_dirs
from di_effect_tooling.repo.openspec_tasks_status import read_openspec_tasks_status

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'active_change_dir',
    'archive_root',
    'build_archive_wrapper_command',
    'classify_archive_failure',
    'render_archive_failure_lines',
    'render_archive_postcondition_failure',
    'resolve_archived_change_dir',
    'verify_archive_postconditions',
]

# ============================================================================
# Types and Constants
# ============================================================================

_OPENSPEC_ACTIVE_ROOT = Path('openspec/changes')
_ARCHIVE_TASKS_NAME = 'tasks.md'
_ARCHIVE_RESULT_RE = re.compile(r"archived as '(?P<folder>[^']+)'", flags=re.IGNORECASE)
_ARCHIVE_POSTCONDITION_MESSAGES = {
    'active_change_still_exists': (
        'Archive postcondition failed: the active change still exists after archive cleanup.'
    ),
    'missing_archive_dir': 'Archive postcondition failed: canonical archive directory was not found.',
    'missing_archive_tasks': 'Archive postcondition failed: archive tasks.md is missing.',
    'archive_tasks_not_archived': (
        'Archive postcondition failed: archive tasks.md is not marked archived.'
    ),
    'archive_tasks_missing_progress': (
        'Archive postcondition failed: archive tasks.md is missing progress metadata.'
    ),
    'archive_tasks_incomplete': (
        'Archive postcondition failed: archive tasks.md is not fully completed.'
    ),
}

# ============================================================================
# Public API
# ============================================================================


def active_change_dir(root: Path, change: str) -> Path:
    """Return the active change directory for one change slug.

    Args:
        root (Path): Repository root.
        change (str): Change slug.

    Returns:
        Path: Active change directory.
    """
    return root / _OPENSPEC_ACTIVE_ROOT / change


def archive_root(root: Path) -> Path:
    """Return the canonical OpenSpec archive root.

    Args:
        root (Path): Repository root.

    Returns:
        Path: Canonical archive root.
    """
    return root / OPENSPEC_ARCHIVE_ROOT


def build_archive_wrapper_command(
    change: str,
    *,
    yes: bool = False,
    skip_specs: bool = False,
    force_skip_specs: bool = False,
) -> str:
    """Return a copy-pasteable archive wrapper command.

    Args:
        change (str): Change slug to archive.
        yes (bool): Whether `--yes` is already set.
        skip_specs (bool): Whether `--skip-specs` is already set.
        force_skip_specs (bool): Whether to force `--skip-specs` into the rendered command.

    Returns:
        str: Wrapper command.
    """
    command = [
        'python',
        '-m',
        'scripts.maintenance.archive_openspec_change',
        str(change or '').strip(),
    ]
    if yes:
        command.append('--yes')
    if force_skip_specs or skip_specs:
        command.append('--skip-specs')
    return ' '.join(token for token in command if token)


def classify_archive_failure(
    *,
    returncode: int,
    stdout: str,
    stderr: str,
    active_change_still_exists: bool,
) -> Optional[str]:
    """Return a best-effort archive failure classification.

    Args:
        returncode (int): Archive command exit code.
        stdout (str): Captured stdout.
        stderr (str): Captured stderr.
        active_change_still_exists (bool): Whether the active change still exists after archive.

    Returns:
        Optional[str]: Failure code when archive should be treated as failed, otherwise `None`.
    """
    output = '\n'.join(part for part in (stdout, stderr) if part).strip().lower()
    spec_patch_drift = 'failed for header' in output or (
        'specs to update:' in output and 'not found' in output
    )
    if returncode != 0:
        if spec_patch_drift:
            return 'spec_patch_drift'
        return 'nonzero_exit'
    if not active_change_still_exists:
        return None
    if spec_patch_drift:
        return 'spec_patch_drift'
    if 'aborted. no files were changed.' in output:
        return 'no_state_change'
    return 'active_change_still_exists'


def render_archive_failure_lines(
    reason: str,
    *,
    retry_command: Optional[str] = None,
) -> Tuple[str, ...]:
    """Return human-oriented archive failure summary lines.

    Args:
        reason (str): Failure code from `classify_archive_failure`.
        retry_command (Optional[str]): Optional wrapper retry command to render.

    Returns:
        Tuple[str, ...]: Output lines to emit.
    """
    lines = []
    if reason == 'spec_patch_drift':
        lines.append(
            'OpenSpec archive likely aborted while patching live specs; delta requirement headers do not match the current live spec.'
        )
        if retry_command:
            lines.append(
                'If live specs are already synchronized elsewhere, rerun archive with --skip-specs: {0}'.format(
                    retry_command
                )
            )
        else:
            lines.append(
                'If live specs are already synchronized elsewhere, rerun archive with --skip-specs.'
            )
    elif reason == 'no_state_change':
        lines.append('OpenSpec archive reported success but made no state change.')
    elif reason == 'active_change_still_exists':
        lines.append('OpenSpec archive returned success but the active change still exists.')
    lines.append('OpenSpec archive failed before repo-local cleanup.')
    return tuple(lines)


def resolve_archived_change_dir(root: Path, change: str, stdout: str) -> Optional[Path]:
    """Return the archived change directory from command output or filesystem scan.

    Args:
        root (Path): Repository root.
        change (str): Archived change slug.
        stdout (str): Captured archive stdout.

    Returns:
        Optional[Path]: Resolved archive directory when available.
    """
    resolved_archive_root = archive_root(root)
    match = _ARCHIVE_RESULT_RE.search(stdout)
    if match is not None:
        folder = str(match.group('folder') or '').strip()
        if folder:
            return resolved_archive_root / folder
    matches = [
        folder
        for folder in collect_canonical_archive_dirs(resolved_archive_root)
        if folder.name == change or folder.name.endswith('-{0}'.format(change))
    ]
    if not matches:
        return None
    return sorted(matches, key=lambda path: path.name)[-1]


def verify_archive_postconditions(root: Path, change: str, stdout: str) -> Optional[str]:
    """Return a postcondition failure code when archive outputs are incomplete.

    Args:
        root (Path): Repository root.
        change (str): Archived change slug.
        stdout (str): Captured archive stdout.

    Returns:
        Optional[str]: Postcondition failure code, otherwise `None`.
    """
    if active_change_dir(root, change).is_dir():
        return 'active_change_still_exists'
    resolved_archive_dir = resolve_archived_change_dir(root, change, stdout)
    if resolved_archive_dir is None or not resolved_archive_dir.is_dir():
        return 'missing_archive_dir'
    tasks_path = resolved_archive_dir / _ARCHIVE_TASKS_NAME
    if not tasks_path.is_file():
        return 'missing_archive_tasks'
    status = read_openspec_tasks_status(tasks_path)
    if not status.is_archived:
        return 'archive_tasks_not_archived'
    if not status.has_progress:
        return 'archive_tasks_missing_progress'
    if not status.progress_is_complete:
        return 'archive_tasks_incomplete'
    return None


def render_archive_postcondition_failure(reason: str) -> str:
    """Return one archive postcondition failure message.

    Args:
        reason (str): Postcondition failure code from `verify_archive_postconditions`.

    Returns:
        str: Human-oriented failure message.
    """
    return _ARCHIVE_POSTCONDITION_MESSAGES.get(reason, 'Archive postcondition failed.')
