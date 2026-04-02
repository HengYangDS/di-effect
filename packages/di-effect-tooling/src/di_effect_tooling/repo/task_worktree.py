"""Task-worktree bootstrap helpers.

Responsibility: Create or reuse canonical linked task worktrees safely.
Usage: Import from agent/runtime entrypoints that need task-scoped execution roots.
Boundary: Delegates primary-worktree discovery/repair to worktree_runtime and mutates git only through `git worktree add`.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import NamedTuple
from typing import Optional
from typing import Tuple

from di_effect_tooling.git.commands import git_ref_exists
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo._worktree_common import assert_worktree_target_available
from di_effect_tooling.repo._worktree_common import clear_branch_upstream_if_matches
from di_effect_tooling.repo._worktree_common import same_path
from di_effect_tooling.repo.integration_branch import resolve_authoritative_integration_ref
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo
from di_effect_tooling.repo.worktree_runtime import build_default_task_worktree_path
from di_effect_tooling.repo.worktree_runtime import evaluate_primary_worktree_branch
from di_effect_tooling.repo.worktree_runtime import list_git_worktrees
from di_effect_tooling.repo.worktree_runtime import normalize_task_branch_name
from di_effect_tooling.repo.worktree_runtime import prune_git_worktrees
from di_effect_tooling.repo.worktree_runtime import repair_primary_worktree_branch

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'TaskWorktreeBootstrapResult',
    'ensure_task_worktree',
]

# ============================================================================
# Public API
# ============================================================================


class TaskWorktreeBootstrapResult(NamedTuple):
    """Structured result for one task-worktree bootstrap cycle.

    Attributes:
        task_branch (str): Canonical ``task/*`` branch token.
        worktree_path (Path): Resolved task-worktree checkout path.
        created (bool): Whether the worktree was created during this call.
        reused_existing (bool): Whether an already-active task worktree was reused.
        primary_status (PrimaryWorktreeStatus): Evaluated primary-worktree status after bootstrap.
    """

    task_branch: str
    worktree_path: Path
    created: bool
    reused_existing: bool
    primary_status: PrimaryWorktreeStatus


def ensure_task_worktree(
    root: Path,
    *,
    branch_name: object,
    current_root: Optional[Path] = None,
    target_path: Optional[Path] = None,
    base_ref: Optional[str] = None,
    expected_primary_branch: Optional[str] = None,
    repair_primary: bool = True,
) -> TaskWorktreeBootstrapResult:
    """Create or reuse the canonical task worktree for one ``task/*`` branch.

    Args:
        root (Path): Repository root for the current checkout context.
        branch_name (object): Candidate task branch token.
        current_root (Optional[Path]): Current checkout root when running from a linked worktree.
        target_path (Optional[Path]): Explicit task-worktree path override.
        base_ref (Optional[str]): Explicit start ref for new task branches.
        expected_primary_branch (Optional[str]): Explicit primary branch override.
        repair_primary (bool): Whether to repair the primary checkout before bootstrapping.

    Returns:
        TaskWorktreeBootstrapResult: Structured bootstrap result.

    Raises:
        RuntimeError: If the primary checkout cannot be repaired or git worktree creation fails.
    """
    task_branch = normalize_task_branch_name(branch_name)
    if repair_primary:
        status = repair_primary_worktree_branch(
            root,
            current_root=current_root,
            expected_branch=expected_primary_branch,
        )
    else:
        status = evaluate_primary_worktree_branch(
            root,
            current_root=current_root,
            expected_branch=expected_primary_branch,
        )
    primary_root = status.primary_worktree.path
    prune_git_worktrees(primary_root)
    worktrees = list_git_worktrees(primary_root)
    resolved_target = (
        Path(target_path).resolve()
        if target_path is not None
        else build_default_task_worktree_path(primary_root, task_branch).resolve()
    )
    existing_worktree = _find_branch_worktree(worktrees, task_branch)
    if existing_worktree is not None:
        if target_path is not None and not _same_path(existing_worktree.path, resolved_target):
            message = (
                'Task branch {0} is already checked out at {1}; refusing conflicting target {2}.'
            ).format(
                task_branch,
                existing_worktree.path.as_posix(),
                resolved_target.as_posix(),
            )
            raise RuntimeError(message)
        if repair_primary:
            final_status = repair_primary_worktree_branch(
                primary_root,
                current_root=current_root,
                expected_branch=status.expected_branch,
            )
        else:
            final_status = evaluate_primary_worktree_branch(
                primary_root,
                current_root=current_root,
                expected_branch=status.expected_branch,
            )
        _repair_task_branch_upstream(
            primary_root,
            branch_name=task_branch,
            expected_branch=status.expected_branch,
        )
        return TaskWorktreeBootstrapResult(
            task_branch=task_branch,
            worktree_path=existing_worktree.path.resolve(),
            created=False,
            reused_existing=True,
            primary_status=final_status,
        )
    _assert_task_worktree_target_available(worktrees, resolved_target)
    command = _build_task_worktree_add_command(
        primary_root,
        branch_name=task_branch,
        target_path=resolved_target,
        base_ref=base_ref,
        expected_branch=status.expected_branch,
    )
    result = run_command(
        command,
        cwd=primary_root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'git worktree add failed: {0}'.format(detail or 'unknown error')
        raise RuntimeError(message)
    _repair_task_branch_upstream(
        primary_root,
        branch_name=task_branch,
        expected_branch=status.expected_branch,
    )
    if repair_primary:
        final_status = repair_primary_worktree_branch(
            primary_root,
            current_root=current_root,
            expected_branch=status.expected_branch,
        )
    else:
        final_status = evaluate_primary_worktree_branch(
            primary_root,
            current_root=current_root,
            expected_branch=status.expected_branch,
        )
    return TaskWorktreeBootstrapResult(
        task_branch=task_branch,
        worktree_path=resolved_target,
        created=True,
        reused_existing=False,
        primary_status=final_status,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _build_task_worktree_add_command(
    root: Path,
    *,
    branch_name: str,
    target_path: Path,
    base_ref: Optional[str],
    expected_branch: str,
) -> list:
    """Return one ``git worktree add`` command for a task branch.

    Args:
        root (Path): Repository root.
        branch_name (str): Canonical ``task/*`` branch name.
        target_path (Path): Filesystem path for the linked task worktree.
        base_ref (Optional[str]): Explicit start ref override for new task branches.
        expected_branch (str): Expected integration branch used when resolving the default base ref.

    Returns:
        list: Git command tokens for `git worktree add`.
    """
    local_branch_ref = 'refs/heads/{0}'.format(branch_name)
    if git_ref_exists(root, local_branch_ref):
        return ['git', 'worktree', 'add', str(target_path), branch_name]
    start_ref = _resolve_task_worktree_start_ref(
        root,
        expected_branch=expected_branch,
        requested=base_ref,
    )
    return ['git', 'worktree', 'add', '--no-track', '-b', branch_name, str(target_path), start_ref]


def _resolve_task_worktree_start_ref(
    root: Path,
    *,
    expected_branch: str,
    requested: Optional[str],
) -> str:
    """Return the start ref used for new task-worktree branches.

    Args:
        root (Path): Repository root.
        expected_branch (str): Expected integration branch used for default base resolution.
        requested (Optional[str]): Explicit base ref override.

    Returns:
        str: Existing Git ref used to seed the new task branch.

    Raises:
        RuntimeError: If the requested base ref is missing or the authoritative base ref cannot be resolved.
    """
    candidate = str(requested or '').strip()
    if candidate:
        if git_ref_exists(root, candidate):
            return candidate
        message = 'Requested base ref does not exist: {0}'.format(candidate)
        raise RuntimeError(message)
    try:
        return resolve_authoritative_integration_ref(
            root,
            branch_name=expected_branch,
        )
    except RuntimeError as exc:
        message = 'Unable to resolve task worktree base ref for {0}: {1}'.format(
            expected_branch,
            exc,
        )
        raise RuntimeError(message) from exc


def _find_branch_worktree(
    worktrees: Tuple[WorktreeInfo, ...],
    branch_name: str,
) -> Optional[WorktreeInfo]:
    """Return the active worktree row for one branch, if present.

    Args:
        worktrees (Tuple[WorktreeInfo, ...]): Active git worktree rows.
        branch_name (str): Branch name to locate.

    Returns:
        Optional[WorktreeInfo]: Matching worktree row when the branch is already checked out.
    """
    for worktree in worktrees:
        if worktree.branch == branch_name and not worktree.is_prunable:
            return worktree
    return None


def _repair_task_branch_upstream(
    root: Path,
    *,
    branch_name: str,
    expected_branch: str,
) -> None:
    """Clear accidental integration-branch upstreams from task branches.

    Args:
        root (Path): Repository root.
        branch_name (str): Local task branch name.
        expected_branch (str): Canonical integration branch that must not remain as upstream.
    """
    clear_branch_upstream_if_matches(
        root,
        branch_name=branch_name,
        expected_branch=expected_branch,
        failure_label='task branch upstream',
        resolve_upstream=_resolve_branch_upstream,
        command_runner=run_command,
    )


def _resolve_branch_upstream(root: Path, *, branch_name: str) -> str:
    """Return the configured upstream for one branch, if present.

    Args:
        root (Path): Repository root.
        branch_name (str): Branch name whose upstream should be inspected.

    Returns:
        str: Upstream short ref, or an empty string when none is configured.

    Raises:
        RuntimeError: If Git cannot inspect the branch upstream.
    """
    result = run_command(
        [
            'git',
            'for-each-ref',
            '--format=%(upstream:short)',
            'refs/heads/{0}'.format(branch_name),
        ],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Unable to inspect upstream for {0}: {1}'.format(
            branch_name,
            detail or 'unknown error',
        )
        raise RuntimeError(message)
    return str(result.stdout or '').strip()


def _same_path(left: Path, right: Path) -> bool:
    """Return whether two paths resolve to the same filesystem location.

    Args:
        left (Path): First candidate path.
        right (Path): Second candidate path.

    Returns:
        bool: True when both paths resolve to the same filesystem location.
    """
    return same_path(left, right)


def _assert_task_worktree_target_available(
    worktrees: Tuple[WorktreeInfo, ...],
    target_path: Path,
) -> None:
    """Reject conflicting task-worktree paths.

    Args:
        worktrees (Tuple[WorktreeInfo, ...]): Active git worktree rows.
        target_path (Path): Candidate filesystem path for the task worktree.
    """
    active_worktrees = tuple(
        worktree for worktree in worktrees if not getattr(worktree, 'is_prunable', False)
    )
    assert_worktree_target_available(active_worktrees, target_path)
