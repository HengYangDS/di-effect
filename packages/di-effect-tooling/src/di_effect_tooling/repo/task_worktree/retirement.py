"""Task-worktree retirement helpers.

Responsibility: Remove clean task worktrees and archive the backing local task refs.
Usage: Import from repo-local git cleanup scripts once a task has landed.
Boundary: Remove active linked task worktrees only when they are clean, not current, and either
already landed or explicitly selected for preservation-only cleanup.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Sequence

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.git.commands.graph import git_ref_is_landed
from di_effect_tooling.git.commands.refs import git_is_dirty
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.checked import require_command_ok
from di_effect_tooling.repo.task_branch.archive import TaskBranchRefArchiveBatchResult
from di_effect_tooling.repo.task_branch.archive import archive_task_branch_refs
from di_effect_tooling.repo.task_worktree.branches.identity import normalize_task_branch_name
from di_effect_tooling.repo.task_worktree.primary.repair import prune_git_worktrees
from di_effect_tooling.repo.task_worktree.primary.status import evaluate_primary_worktree_branch
from di_effect_tooling.repo.task_worktree.primary.status import list_git_worktrees
from di_effect_tooling.repo.task_worktree.support.paths import find_active_branch_worktree
from di_effect_tooling.repo.task_worktree.support.paths import same_path

# ============================================================================
# Public API
# ============================================================================


@frozen
class TaskWorktreeRetirementResult:
    """Structured result for one task-worktree retirement cycle."""

    branch_name: str
    worktree_path: Path
    archive_result: TaskBranchRefArchiveBatchResult


def retire_task_worktree(
    root: Path,
    *,
    branch_name: object,
    current_root: Optional[Path] = None,
    archive_root: Optional[Path] = None,
    expected_primary_branch: Optional[str] = None,
    preserve_unlanded: bool = False,
    delete: bool = False,
) -> TaskWorktreeRetirementResult:
    """Retire one clean task worktree and archive its local ref."""
    normalized_branch = normalize_task_branch_name(branch_name)
    status = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
        expected_branch=expected_primary_branch,
    )
    primary_root = status.primary_worktree.path.resolve()
    current_checkout_root = status.current_root.resolve()
    prune_git_worktrees(primary_root)
    task_worktree_info = find_active_branch_worktree(
        list_git_worktrees(primary_root),
        normalized_branch,
    )
    task_worktree = task_worktree_info.path.resolve() if task_worktree_info is not None else None
    if task_worktree is None:
        message = (
            f'Task branch {normalized_branch} is not checked out in an active worktree. '
            'Use archive_task_branch_refs for ref-only cleanup.'
        )
        raise RuntimeError(message)
    if same_path(current_checkout_root, task_worktree):
        message = (
            f'Task worktree {task_worktree.as_posix()} is the current checkout. '
            'Run this command from the primary checkout or another linked worktree.'
        )
        raise RuntimeError(message)
    if task_worktree_info is not None and task_worktree_info.is_locked:
        detail = str(task_worktree_info.lock_reason or '').strip()
        message = (
            f'Task worktree is locked for {normalized_branch}: {task_worktree.as_posix()}. '
            'Unlock it before retirement.'
        )
        if detail:
            message = f'{message} reason={detail}'
        raise RuntimeError(message)
    dirty = git_is_dirty(task_worktree)
    if dirty is None:
        message = f'Unable to determine whether task worktree is dirty: {task_worktree.as_posix()}'
        raise RuntimeError(message)
    if dirty:
        message = (
            f'Task worktree is dirty for {normalized_branch}: {task_worktree.as_posix()}. '
            'Commit or hand off the changes before retirement.'
        )
        raise RuntimeError(message)
    landed = git_ref_is_landed(
        primary_root,
        branch_ref=normalized_branch,
        target_ref=status.expected_branch,
    )
    if not landed and not preserve_unlanded:
        message = (
            f'Task branch {normalized_branch} is not yet landed in {status.expected_branch}. '
            'Integrate/export it first, or explicitly enable preservation-only cleanup.'
        )
        raise RuntimeError(message)
    _run_git_checked(
        primary_root,
        ['worktree', 'remove', str(task_worktree)],
        label=f'remove task worktree {normalized_branch}',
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


def _run_git_checked(root: Path, args: Sequence[str], *, label: str) -> None:
    result = run_command(
        ['git', *args],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )
    require_command_ok(result, label)
