"""Git worktree catalog helpers.

Responsibility: Parse and list git worktree state for repo-local tooling.
Usage: Import `list_git_worktrees` and `WorktreeInfo` from governed helpers that need worktree rows.
Boundary: Reads git worktree state only; no branch mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import NamedTuple
from typing import Optional
from typing import Tuple

from di_effect_tooling.process.commands import run_command

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'WorktreeInfo',
    'list_git_worktrees',
]

# ============================================================================
# Types and Constants
# ============================================================================


class WorktreeInfo(NamedTuple):
    """Structured worktree row from ``git worktree list --porcelain``."""

    path: Path
    head: str
    branch: str
    is_detached: bool
    is_bare: bool
    is_primary: bool


# ============================================================================
# Public API
# ============================================================================


def list_git_worktrees(root: Path) -> Tuple[WorktreeInfo, ...]:
    """Return parsed git worktree rows for one repository."""
    result = run_command(
        ['git', 'worktree', 'list', '--porcelain'],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'git worktree list --porcelain failed: {0}'.format(detail or 'unknown')
        raise RuntimeError(message)
    return _parse_worktree_list(str(result.stdout or ''))


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_branch_name(value: object) -> str:
    """Return one normalized branch token."""
    if not isinstance(value, str):
        return ''
    token = value.strip()
    if token.startswith('refs/heads/'):
        token = token[len('refs/heads/') :]
    if token.startswith('origin/'):
        token = token[len('origin/') :]
    return token.strip()


def _parse_worktree_list(payload: str) -> Tuple[WorktreeInfo, ...]:
    """Parse ``git worktree list --porcelain`` payload."""
    rows = []
    current: Optional[dict] = None
    for raw_line in str(payload or '').splitlines():
        line = str(raw_line or '').rstrip()
        if not line:
            if current is not None:
                rows.append(_build_worktree_info(current))
                current = None
            continue
        if line.startswith('worktree '):
            if current is not None:
                rows.append(_build_worktree_info(current))
            current = {'path': line[len('worktree ') :].strip()}
            continue
        if current is None:
            continue
        if ' ' in line:
            key, value = line.split(' ', 1)
            current[key.strip()] = value.strip()
            continue
        current[line] = True
    if current is not None:
        rows.append(_build_worktree_info(current))
    return tuple(rows)


def _build_worktree_info(payload: dict) -> WorktreeInfo:
    """Build one structured worktree row from parsed porcelain fields."""
    raw_path = str(payload.get('path', '') or '').strip()
    if not raw_path:
        raise RuntimeError('Malformed git worktree list output: missing worktree path.')
    path = Path(raw_path).resolve()
    branch_value = _normalize_branch_name(payload.get('branch', ''))
    git_marker = path / '.git'
    return WorktreeInfo(
        path=path,
        head=str(payload.get('HEAD', '') or '').strip(),
        branch=branch_value,
        is_detached=bool(payload.get('detached')) or branch_value in {'', 'HEAD'},
        is_bare=bool(payload.get('bare')),
        is_primary=git_marker.is_dir(),
    )
