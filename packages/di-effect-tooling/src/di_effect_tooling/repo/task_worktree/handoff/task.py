"""Dirty task-worktree handoff orchestration.

Responsibility: orchestrate dirty task-worktree handoff into a clean linked task worktree.
Usage: import from CLI surfaces and closeout flows that preserve dirty task state.
Boundary: orchestration only; branch resolution and transfer live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.git.commands.graph import git_ref_is_landed
from di_effect_tooling.repo.task_worktree.bootstrap.control import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.task_worktree.bootstrap.control import ensure_task_worktree
from di_effect_tooling.repo.task_worktree.branches.identity import normalize_task_branch_name
from di_effect_tooling.repo.task_worktree.handoff.branches import (
    resolve_task_worktree_handoff_branch,
)
from di_effect_tooling.repo.task_worktree.handoff.scope import DirtyWorktreeScope
from di_effect_tooling.repo.task_worktree.handoff.scope import collect_dirty_worktree_scope
from di_effect_tooling.repo.task_worktree.handoff.transfer import apply_scope_to_worktree
from di_effect_tooling.repo.task_worktree.handoff.transfer import drop_scope_from_checkout
from di_effect_tooling.repo.task_worktree.handoff.transfer import require_clean_handoff_target
from di_effect_tooling.repo.task_worktree.primary.status import PrimaryWorktreeStatus
from di_effect_tooling.repo.task_worktree.primary.status import evaluate_primary_worktree_branch
from di_effect_tooling.repo.task_worktree.primary.status import list_git_worktrees
from di_effect_tooling.repo.task_worktree.retirement import TaskWorktreeRetirementResult
from di_effect_tooling.repo.task_worktree.retirement import retire_task_worktree
from di_effect_tooling.repo.task_worktree.support.paths import find_active_branch_worktree
from di_effect_tooling.repo.task_worktree.support.paths import same_path

# ============================================================================
# Public API
# ============================================================================


@frozen
class DirtyTaskWorktreeHandoffResult:
    """Structured result for one dirty task-worktree handoff."""

    source_status: PrimaryWorktreeStatus
    source_branch: str
    source_worktree_path: Path
    task_branch: str
    worktree_path: Path
    bootstrap: TaskWorktreeBootstrapResult
    scope: DirtyWorktreeScope
    dropped_from_source: bool
    retirement_result: Optional[TaskWorktreeRetirementResult]


# Explicit keyword parameters mirror the closeout/CLI orchestration surface.


def handoff_dirty_task_worktree(  # noqa: PLR0913
    root: Path,
    *,
    source_branch: object,
    current_root: Optional[Path] = None,
    branch_name: Optional[object] = None,
    target_path: Optional[Path] = None,
    base_ref: Optional[str] = None,
    archive_root: Optional[Path] = None,
    expected_primary_branch: Optional[str] = None,
    drop_source: bool = False,
    retire_source: bool = False,
    delete: bool = False,
) -> DirtyTaskWorktreeHandoffResult:
    """Transfer dirty task-worktree state into a clean linked task worktree."""
    _validate_dirty_task_handoff_request(
        drop_source=drop_source,
        retire_source=retire_source,
    )
    source = _resolve_dirty_task_handoff_source(
        root,
        source_branch=source_branch,
        current_root=current_root,
        expected_primary_branch=expected_primary_branch,
    )
    target = _prepare_dirty_task_handoff_target(
        root,
        source=source,
        branch_name=branch_name,
        target_path=target_path,
        base_ref=base_ref,
    )
    apply_scope_to_worktree(
        source_root=source.source_worktree,
        target_root=target.worktree_path,
        scope=source.scope,
    )
    dropped, retirement_result = _finalize_dirty_task_handoff(
        source=source,
        drop_source=drop_source,
        retire_source=retire_source,
        archive_root=archive_root,
        delete=delete,
    )
    return DirtyTaskWorktreeHandoffResult(
        source_status=source.status,
        source_branch=source.source_branch,
        source_worktree_path=source.source_worktree,
        task_branch=target.task_branch,
        worktree_path=target.worktree_path,
        bootstrap=target.bootstrap,
        scope=source.scope,
        dropped_from_source=dropped,
        retirement_result=retirement_result,
    )


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _DirtyTaskHandoffSource:
    """Resolved source context for dirty task-worktree handoff."""

    status: PrimaryWorktreeStatus
    primary_root: Path
    source_branch: str
    source_worktree: Path
    scope: DirtyWorktreeScope


@frozen
class _DirtyTaskHandoffTarget:
    """Prepared target context for dirty task-worktree handoff."""

    task_branch: str
    worktree_path: Path
    bootstrap: TaskWorktreeBootstrapResult


def _validate_dirty_task_handoff_request(*, drop_source: bool, retire_source: bool) -> None:
    if not retire_source or drop_source:
        return
    message = (
        'retire_source requires drop_source=True so the source task worktree is clean before '
        'retirement.'
    )
    raise RuntimeError(message)


def _resolve_dirty_task_handoff_source(
    root: Path,
    *,
    source_branch: object,
    current_root: Optional[Path],
    expected_primary_branch: Optional[str],
) -> _DirtyTaskHandoffSource:
    status = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
        expected_branch=expected_primary_branch,
    )
    normalized_source_branch = normalize_task_branch_name(source_branch)
    primary_root = status.primary_worktree.path.resolve()
    source_worktree_info = find_active_branch_worktree(
        list_git_worktrees(primary_root),
        normalized_source_branch,
    )
    source_worktree = (
        source_worktree_info.path.resolve() if source_worktree_info is not None else None
    )
    if source_worktree is None:
        message = (
            f'Task branch {normalized_source_branch} is not checked out in an active worktree.'
        )
        raise RuntimeError(message)
    if same_path(status.current_root, source_worktree):
        message = (
            f'Dirty task-worktree handoff for {normalized_source_branch} must run from the primary checkout or another '
            'linked worktree.'
        )
        raise RuntimeError(message)
    scope = collect_dirty_worktree_scope(source_worktree)
    if not scope.has_changes:
        message = f'Task worktree is clean for {normalized_source_branch}; there is no dirty scope to hand off.'
        raise RuntimeError(message)
    return _DirtyTaskHandoffSource(
        status=status,
        primary_root=primary_root,
        source_branch=normalized_source_branch,
        source_worktree=source_worktree,
        scope=scope,
    )


def _prepare_dirty_task_handoff_target(
    root: Path,
    *,
    source: _DirtyTaskHandoffSource,
    branch_name: Optional[object],
    target_path: Optional[Path],
    base_ref: Optional[str],
) -> _DirtyTaskHandoffTarget:
    task_branch = resolve_task_worktree_handoff_branch(
        source_branch=source.source_branch,
        requested=branch_name,
    )
    bootstrap = ensure_task_worktree(
        root,
        branch_name=task_branch,
        current_root=source.status.current_root,
        target_path=target_path,
        base_ref=base_ref,
        expected_primary_branch=source.status.expected_branch,
        repair_primary=False,
    )
    target_root = bootstrap.worktree_path.resolve()
    if same_path(target_root, source.source_worktree):
        message = (
            'Resolved handoff worktree path matches the source task worktree; choose a different '
            'task branch.'
        )
        raise RuntimeError(message)
    require_clean_handoff_target(target_root)
    return _DirtyTaskHandoffTarget(
        task_branch=task_branch,
        worktree_path=target_root,
        bootstrap=bootstrap,
    )


def _finalize_dirty_task_handoff(
    *,
    source: _DirtyTaskHandoffSource,
    drop_source: bool,
    retire_source: bool,
    archive_root: Optional[Path],
    delete: bool,
) -> Tuple[bool, Optional[TaskWorktreeRetirementResult]]:
    if not drop_source:
        return False, None
    if retire_source:
        _require_landed_dirty_task_handoff_source(source)
    drop_scope_from_checkout(source.source_worktree, scope=source.scope)
    if not retire_source:
        return True, None
    retirement_result = retire_task_worktree(
        source.primary_root,
        branch_name=source.source_branch,
        current_root=source.status.current_root,
        archive_root=archive_root,
        expected_primary_branch=source.status.expected_branch,
        delete=delete,
    )
    return True, retirement_result


def _require_landed_dirty_task_handoff_source(source: _DirtyTaskHandoffSource) -> None:
    landed = git_ref_is_landed(
        source.primary_root,
        branch_ref=source.source_branch,
        target_ref=source.status.expected_branch,
    )
    if landed:
        return
    message = (
        f'Source task branch {source.source_branch} is not yet landed in {source.status.expected_branch}; handoff can preserve changes, but '
        'retirement requires a landed source branch.'
    )
    raise RuntimeError(message)
