"""Task-worktree retirement helpers.

Responsibility: Remove clean landed task worktrees and archive the backing local task refs.
Usage: Import from repo-local git cleanup scripts once a task has landed.
Boundary: Remove only active linked task worktrees that are clean and already landed in the expected primary integration branch.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import NamedTuple
from typing import Optional
from typing import Sequence

from di_effect_tooling.git.commands import git_is_dirty
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.task_branch_archive import TaskBranchRefArchiveBatchResult
from di_effect_tooling.repo.task_branch_archive import archive_task_branch_refs
from di_effect_tooling.repo.worktree_runtime import evaluate_primary_worktree_branch
from di_effect_tooling.repo.worktree_runtime import list_git_worktrees
from di_effect_tooling.repo.worktree_runtime import normalize_task_branch_name
from di_effect_tooling.repo.worktree_runtime import prune_git_worktrees

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'TaskWorktreeRetirementResult',
    'retire_task_worktree',
]

# ============================================================================
# Types and Constants
# ============================================================================


class TaskWorktreeRetirementResult(NamedTuple):
    """Structured result for one task-worktree retirement cycle."""

    branch_name: str
    worktree_path: Path
    archive_result: TaskBranchRefArchiveBatchResult


# ============================================================================
# Public API
# ============================================================================


def retire_task_worktree(
    root: Path,
    *,
    branch_name: object,
    current_root: Optional[Path] = None,
    archive_root: Optional[Path] = None,
    expected_primary_branch: Optional[str] = None,
    delete: bool = False,
) -> TaskWorktreeRetirementResult:
    """Retire one landed task worktree and archive its local ref.

    Args:
        root (Path): Repository root for the current checkout context.
        branch_name (object): Task-branch suffix or full ``task/*`` branch name.
        current_root (Optional[Path]): Current checkout root when running from a linked worktree.
        archive_root (Optional[Path]): Explicit archive batch root override.
        expected_primary_branch (Optional[str]): Explicit primary integration branch override.
        delete (bool): Delete the local task ref after archive verification succeeds.

    Returns:
        TaskWorktreeRetirementResult: Structured retirement result.

    Raises:
        RuntimeError: If the task worktree is missing, dirty, not yet landed, or git cleanup fails.
        ValueError: If the task branch token is invalid.
    """
    normalized_branch = normalize_task_branch_name(branch_name)
    status = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
        expected_branch=expected_primary_branch,
    )
    primary_root = status.primary_worktree.path.resolve()
    current_checkout_root = status.current_root.resolve()
    prune_git_worktrees(primary_root)
    task_worktree = _find_task_worktree(primary_root, branch_name=normalized_branch)
    if task_worktree is None:
        message = (
            'Task branch {0} is not checked out in an active worktree. '
            'Use archive_task_branch_refs for ref-only cleanup.'
        ).format(normalized_branch)
        raise RuntimeError(message)
    if _same_path(current_checkout_root, task_worktree):
        message = (
            'Task worktree {0} is the current checkout. '
            'Run this command from the primary checkout or another linked worktree.'
        ).format(task_worktree.as_posix())
        raise RuntimeError(message)
    dirty = git_is_dirty(task_worktree)
    if dirty is None:
        message = 'Unable to determine whether task worktree is dirty: {0}'.format(
            task_worktree.as_posix()
        )
        raise RuntimeError(message)
    if dirty:
        message = (
            'Task worktree is dirty for {0}: {1}. '
            'Commit, stash, or hand off the changes before retirement.'
        ).format(
            normalized_branch,
            task_worktree.as_posix(),
        )
        raise RuntimeError(message)
    if not _branch_is_landed_in_primary(
        primary_root,
        branch_name=normalized_branch,
        primary_branch=status.expected_branch,
    ):
        message = (
            'Task branch {0} is not yet landed in {1}. '
            'Integrate/export it first, or use archive_task_branch_refs for preservation-only cleanup.'
        ).format(
            normalized_branch,
            status.expected_branch,
        )
        raise RuntimeError(message)
    _run_git_checked(
        primary_root,
        ['worktree', 'remove', str(task_worktree)],
        label='remove task worktree {0}'.format(normalized_branch),
    )
    archive_result = archive_task_branch_refs(
        primary_root,
        branch_names=(normalized_branch,),
        current_root=current_checkout_root,
        archive_root=archive_root,
        expected_primary_branch=status.expected_branch,
        delete=delete,
    )
    return TaskWorktreeRetirementResult(
        branch_name=normalized_branch,
        worktree_path=task_worktree.resolve(),
        archive_result=archive_result,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _find_task_worktree(root: Path, *, branch_name: str) -> Optional[Path]:
    """Return the active worktree path for one task branch, if present."""
    for worktree in list_git_worktrees(root):
        if worktree.branch == branch_name and not worktree.is_prunable:
            return worktree.path.resolve()
    return None


def _branch_is_landed_in_primary(root: Path, *, branch_name: str, primary_branch: str) -> bool:
    """Return whether one task branch is already landed in the primary branch."""
    result = run_command(
        ['git', 'merge-base', '--is-ancestor', branch_name, primary_branch],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode == 0:
        return True
    if result.returncode != 1:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to verify merge status for {0}: {1}'.format(
            branch_name,
            detail or 'unknown error',
        )
        raise RuntimeError(message)
    return not _branch_has_unlanded_commits(
        root,
        branch_name=branch_name,
        primary_branch=primary_branch,
    )


def _branch_has_unlanded_commits(root: Path, *, branch_name: str, primary_branch: str) -> bool:
    """Return whether the branch still carries commits whose patches are not in the primary branch."""
    result = run_command(
        ['git', 'cherry', primary_branch, branch_name],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to inspect landed patch status for {0}: {1}'.format(
            branch_name,
            detail or 'unknown error',
        )
        raise RuntimeError(message)
    for raw_line in str(result.stdout or '').splitlines():
        line = raw_line.strip()
        if line.startswith('+ '):
            return True
    return False


def _run_git_checked(root: Path, args: Sequence[str], *, label: str) -> None:
    """Run one git command and raise with context on failure."""
    result = run_command(
        ['git', *args],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode == 0:
        return
    detail = str(result.stderr or result.stdout or '').strip()
    message = 'Failed to {0}: {1}'.format(label, detail or 'unknown error')
    raise RuntimeError(message)


def _same_path(left: Path, right: Path) -> bool:
    """Return whether two paths resolve to the same filesystem location."""
    return os.path.normcase(str(left.resolve())) == os.path.normcase(str(right.resolve()))
