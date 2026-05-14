"""Task-worktree primary status helpers.

Responsibility: inspect git worktree state and classify the primary checkout.
Usage: import from worktree orchestration code that needs structured status snapshots.
Boundary: reads Git state only; repair/mutation helpers live in `repair`.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.git.commands.refs import git_head_branch
from di_effect_tooling.git.commands.refs import git_head_sha
from di_effect_tooling.git.commands.refs import git_is_dirty
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.process.commands.results.checked import command_failure_message
from di_effect_tooling.repo.branch_promotion.policy import normalize_branch_name
from di_effect_tooling.repo.branch_promotion.policy import primary_integration_branch
from di_effect_tooling.repo.task_worktree.support.paths import same_path

# ============================================================================
# Public API
# ============================================================================


@frozen
class WorktreeInfo:
    """Structured worktree row from ``git worktree list --porcelain``."""

    path: Path
    head: str
    branch: str
    is_detached: bool
    is_bare: bool
    is_primary: bool
    is_prunable: bool = False
    prunable_reason: str = ''
    is_locked: bool = False
    lock_reason: str = ''


@frozen
class PrimaryWorktreeStatus:
    """Resolved primary-worktree branch status for one checkout context."""

    current_root: Path
    expected_branch: str
    primary_worktree: WorktreeInfo
    current_worktree: WorktreeInfo
    primary_is_current: bool
    primary_is_dirty: bool
    primary_matches_expected: bool


def list_git_worktrees(root: Path) -> Tuple[WorktreeInfo, ...]:
    """Return parsed git worktree rows for one repository."""
    result = run_command(
        ['git', 'worktree', 'list', '--porcelain'],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )
    if not command_ok(result):
        raise RuntimeError(
            command_failure_message(
                'run git worktree list --porcelain',
                result,
                default_detail='unknown',
            )
        )
    return _parse_worktree_list(command_stdout(result))


def evaluate_primary_worktree_branch(
    root: Path,
    *,
    current_root: Optional[Path] = None,
    expected_branch: Optional[str] = None,
) -> PrimaryWorktreeStatus:
    """Return the primary-worktree branch status for one checkout."""
    expected = (
        normalize_branch_name(expected_branch) if expected_branch else primary_integration_branch()
    )
    if not expected:
        raise RuntimeError('Expected primary branch resolved to empty.')
    resolved_current_root = (current_root or root).resolve()
    worktrees = list_git_worktrees(root)
    primary = _primary_worktree(worktrees)
    current = _find_worktree(worktrees, resolved_current_root) or _live_worktree_info(
        resolved_current_root
    )
    dirty = git_is_dirty(primary.path)
    if dirty is None:
        message = (
            f'Unable to determine whether primary worktree is dirty: {primary.path.as_posix()}'
        )
        raise RuntimeError(message)
    return PrimaryWorktreeStatus(
        current_root=resolved_current_root,
        expected_branch=expected,
        primary_worktree=primary,
        current_worktree=current,
        primary_is_current=same_path(primary.path, resolved_current_root),
        primary_is_dirty=bool(dirty),
        primary_matches_expected=primary.branch == expected,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_worktree_list(payload: str) -> Tuple[WorktreeInfo, ...]:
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
    raw_path = str(payload.get('path', '') or '').strip()
    if not raw_path:
        raise RuntimeError('Malformed git worktree list output: missing worktree path.')
    path = Path(raw_path).resolve()
    branch_value = normalize_branch_name(payload.get('branch', ''))
    git_marker = path / '.git'
    raw_prunable = payload.get('prunable', '')
    prunable_reason = str(raw_prunable or '').strip() if raw_prunable is not True else ''
    raw_locked = payload.get('locked', '')
    lock_reason = str(raw_locked or '').strip() if raw_locked is not True else ''
    gitdir_locked, gitdir_lock_reason = _locked_from_worktree_gitdir(path)
    if not raw_locked and gitdir_locked:
        raw_locked = True
        lock_reason = gitdir_lock_reason
    path_missing = not path.exists()
    if path_missing and not prunable_reason:
        prunable_reason = 'worktree path missing'
    return WorktreeInfo(
        path=path,
        head=str(payload.get('HEAD', '') or '').strip(),
        branch=branch_value,
        is_detached=bool(payload.get('detached')) or branch_value in {'', 'HEAD'},
        is_bare=bool(payload.get('bare')),
        is_primary=git_marker.is_dir(),
        is_prunable=bool(raw_prunable) or path_missing,
        prunable_reason=prunable_reason,
        is_locked=bool(raw_locked),
        lock_reason=lock_reason,
    )


def _locked_from_worktree_gitdir(path: Path) -> Tuple[bool, str]:
    git_marker = path / '.git'
    if not git_marker.is_file():
        return False, ''
    try:
        marker_text = read_text(git_marker, encoding='utf-8')
    except OSError:
        return False, ''
    prefix = 'gitdir:'
    marker_text = marker_text.strip()
    if not marker_text.lower().startswith(prefix):
        return False, ''
    raw_gitdir = marker_text[len(prefix) :].strip()
    if not raw_gitdir:
        return False, ''
    gitdir = Path(raw_gitdir)
    if not gitdir.is_absolute():
        gitdir = (path / gitdir).resolve()
    locked_path = gitdir / 'locked'
    if not locked_path.exists():
        return False, ''
    try:
        return True, read_text(locked_path, encoding='utf-8').strip()
    except OSError:
        return True, ''


def _primary_worktree(worktrees: Tuple[WorktreeInfo, ...]) -> WorktreeInfo:
    for worktree in worktrees:
        if worktree.is_primary:
            return worktree
    if worktrees:
        return worktrees[0]
    raise RuntimeError('git worktree list returned no worktrees.')


def _find_worktree(
    worktrees: Tuple[WorktreeInfo, ...],
    current_root: Path,
) -> Optional[WorktreeInfo]:
    for worktree in worktrees:
        if same_path(worktree.path, current_root):
            return worktree
    return None


def _live_worktree_info(root: Path) -> WorktreeInfo:
    branch = normalize_branch_name(git_head_branch(root))
    return WorktreeInfo(
        path=root.resolve(),
        head=str(git_head_sha(root) or '').strip(),
        branch='' if branch == 'HEAD' else branch,
        is_detached=branch in {'', 'HEAD'},
        is_bare=False,
        is_primary=(root / '.git').is_dir(),
        is_prunable=False,
        prunable_reason='',
        is_locked=False,
        lock_reason='',
    )
