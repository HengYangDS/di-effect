"""Shared linked-worktree path and target helpers.

Responsibility: centralize canonical path derivation plus linked-worktree target validation.
Usage: import from task-worktree branch, creation, handoff, and bootstrap modules.
Boundary: path and target checks only; upstream hygiene and bootstrap orchestration stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import TYPE_CHECKING
from typing import Callable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.git.commands.refs import git_ref_exists
from di_effect_tooling.repo.branch_naming import branch_name_slug

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_tooling.repo.task_worktree.primary.status import WorktreeInfo

# ============================================================================
# Public API
# ============================================================================


def same_path(left: Path, right: Path) -> bool:
    """Return whether two paths resolve to the same filesystem location."""
    return os.path.normcase(str(left.resolve())) == os.path.normcase(str(right.resolve()))


def build_default_worktree_path(primary_root: Path, branch_name: object) -> Path:
    """Return the canonical sibling path for one linked worktree branch."""
    suffix = branch_name_slug(branch_name)
    return primary_root.parent / f'{primary_root.name}-{suffix}'


def build_worktree_add_command(
    root: Path,
    *,
    branch_name: str,
    target_path: Path,
    resolve_start_ref: Callable[[Path], str],
    ref_exists: Callable[[Path, str], bool] = git_ref_exists,
) -> List[str]:
    """Return one ``git worktree add`` command for a linked branch."""
    local_branch_ref = f'refs/heads/{branch_name}'
    if ref_exists(root, local_branch_ref):
        return ['git', 'worktree', 'add', str(target_path), branch_name]
    start_ref = resolve_start_ref(root)
    return ['git', 'worktree', 'add', '--no-track', '-b', branch_name, str(target_path), start_ref]


def assert_worktree_target_available(
    worktrees: Tuple['WorktreeInfo', ...],
    target_path: Path,
) -> None:
    """Reject conflicting linked-worktree target paths."""
    for worktree in worktrees:
        if same_path(worktree.path, target_path):
            message = f'Target worktree path is already in use: {target_path.as_posix()}.'
            raise RuntimeError(message)
    if not target_path.exists():
        return
    if target_path.is_dir() and not any(target_path.iterdir()):
        return
    message = f'Target worktree path already exists and is not empty: {target_path.as_posix()}.'
    raise RuntimeError(message)


def assert_active_worktree_target_available(
    worktrees: Tuple['WorktreeInfo', ...],
    target_path: Path,
) -> None:
    """Reject conflicting target paths against active non-prunable worktrees."""
    active_worktrees = tuple(
        worktree for worktree in worktrees if not getattr(worktree, 'is_prunable', False)
    )
    assert_worktree_target_available(active_worktrees, target_path)


def find_active_branch_worktree(
    worktrees: Tuple['WorktreeInfo', ...],
    branch_name: str,
) -> Optional['WorktreeInfo']:
    """Return the active worktree row for one branch, if present."""
    for worktree in worktrees:
        if worktree.branch == branch_name and not worktree.is_prunable:
            return worktree
    return None
