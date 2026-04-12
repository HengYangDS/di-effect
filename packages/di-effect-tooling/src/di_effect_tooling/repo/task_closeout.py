"""Task closeout audit and orchestration helpers.

Responsibility: Audit task-closeout backlog and compose explicit local-first task branch closeout.
Usage: Import from task-closeout scripts or focused unit tests.
Boundary: Reads git branch and worktree state while delegating git mutations to tracked helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Any
from typing import Dict
from typing import NamedTuple
from typing import Optional
from typing import Tuple

from di_effect_tooling.git.commands import git_is_dirty
from di_effect_tooling.git.commands import git_ref_exists
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.branch_replay_probe import probe_task_branch_replay
from di_effect_tooling.repo.task_branch_archive import TaskBranchRefArchiveBatchResult
from di_effect_tooling.repo.task_branch_archive import archive_task_branch_refs
from di_effect_tooling.repo.task_branch_integration import TaskBranchIntegrationResult
from di_effect_tooling.repo.task_branch_integration import integrate_task_branch
from di_effect_tooling.repo.task_closeout_classification import audit_reason_codes
from di_effect_tooling.repo.task_closeout_classification import classify_audit_entry
from di_effect_tooling.repo.task_closeout_classification import integrated_replay_status
from di_effect_tooling.repo.task_execution import current_execution_for_task
from di_effect_tooling.repo.task_execution import execution_registry_lock_path
from di_effect_tooling.repo.task_execution import execution_registry_path
from di_effect_tooling.repo.task_execution import load_executions
from di_effect_tooling.repo.task_execution import record_task_closeout
from di_effect_tooling.repo.task_identity import task_id_from_task_branch
from di_effect_tooling.repo.task_worktree_retirement import TaskWorktreeRetirementResult
from di_effect_tooling.repo.task_worktree_retirement import retire_task_worktree
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import evaluate_primary_worktree_branch
from di_effect_tooling.repo.worktree_runtime import list_git_worktrees
from di_effect_tooling.repo.worktree_runtime import normalize_task_branch_name
from di_effect_tooling.repo.worktree_runtime import prune_git_worktrees

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'TaskBranchCloseoutResult',
    'TaskCloseoutAuditEntry',
    'audit_task_closeout',
    'closeout_task_branch',
]

# ============================================================================
# Types and Constants
# ============================================================================

_MAX_AUTO_CLOSEOUT_UNLANDED_COMMITS = 15
_MAX_AUTO_CLOSEOUT_PRIMARY_DRIFT = 50
_MAX_AUTO_CLOSEOUT_PRIMARY_DRIFT_BRANCH_COMMITS = 5
_MAX_AUTO_CLOSEOUT_ACTIVE_CHANGES = 1


class TaskCloseoutAuditEntry(NamedTuple):
    """Structured task-closeout classification row for one task branch.

    Attributes:
        branch_name (str): Task branch name represented by the audit row.
        branch_head (Optional[str]): Current local branch HEAD SHA when the branch exists.
        has_active_worktree (bool): Whether the task branch is checked out in an active worktree.
        worktree_path (Optional[Path]): Active task-worktree path for the branch, when present.
        worktree_dirty (Optional[bool]): Dirty-state probe result for the active worktree.
        landed_in_primary (bool): Whether the task branch content is already landed in primary.
        classification (str): Closeout classification assigned to the branch.
        branch_to_primary_unique_count (int): Commits unique to the task branch versus primary.
        primary_to_branch_unique_count (int): Commits unique to primary versus the task branch.
        reason_codes (Tuple[str, ...]): Reason codes that explain the classification outcome.
        recommended_command (Optional[str]): Canonical closeout command when auto-closeout is
            appropriate.
        task_id (str): Stable task identifier resolved from the branch name.
        execution_id (str): Current execution identifier associated with the task, when present.
        execution_task_branch (str): Execution registry task branch associated with the task.
        execution_disposition (str): Execution registry disposition for the current execution.
        replay_status (str): Replay probe status for the branch.
        replay_conflict_paths (Tuple[str, ...]): Conflict paths reported by the replay probe.
        replay_failure_detail (Optional[str]): Replay probe failure detail when probing fails.
    """

    branch_name: str
    branch_head: Optional[str]
    has_active_worktree: bool
    worktree_path: Optional[Path]
    worktree_dirty: Optional[bool]
    landed_in_primary: bool
    classification: str
    branch_to_primary_unique_count: int
    primary_to_branch_unique_count: int
    reason_codes: Tuple[str, ...]
    recommended_command: Optional[str]
    task_id: str = ''
    execution_id: str = ''
    execution_task_branch: str = ''
    execution_disposition: str = ''
    replay_status: str = ''
    replay_conflict_paths: Tuple[str, ...] = ()
    replay_failure_detail: Optional[str] = None


class TaskBranchCloseoutResult(NamedTuple):
    """Structured result for one explicit task-closeout run.

    Attributes:
        branch_name (str): Normalized task branch that was closed out.
        integration_result (Optional[TaskBranchIntegrationResult]): Integration result when the
            branch had to be landed during closeout.
        retirement_result (Optional[TaskWorktreeRetirementResult]): Retirement result when an
            active task worktree was retired.
        archive_result (Optional[TaskBranchRefArchiveBatchResult]): Archive result when only the
            task branch refs were archived.
        primary_status (PrimaryWorktreeStatus): Final primary-worktree status after closeout.
    """

    branch_name: str
    integration_result: Optional[TaskBranchIntegrationResult]
    retirement_result: Optional[TaskWorktreeRetirementResult]
    archive_result: Optional[TaskBranchRefArchiveBatchResult]
    primary_status: PrimaryWorktreeStatus


# ============================================================================
# Public API
# ============================================================================


def audit_task_closeout(
    root: Path,
    *,
    current_root: Optional[Path] = None,
    expected_primary_branch: Optional[str] = None,
) -> '_TaskCloseoutAuditResult':
    """Audit local task-closeout backlog.

    Args:
        root (Path): Repository root used to inspect task branches and worktrees.
        current_root (Optional[Path]): Current checkout root for the caller.
        expected_primary_branch (Optional[str]): Optional expected primary branch override.

    Returns:
        _TaskCloseoutAuditResult: Structured audit result for the local task-closeout backlog.
    """
    status = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
        expected_branch=expected_primary_branch,
    )
    primary_root = status.primary_worktree.path.resolve()
    executions = load_executions(registry_path=execution_registry_path(primary_root))
    worktrees = list_git_worktrees(primary_root)
    active_task_worktrees = {
        worktree.branch: worktree.path.resolve()
        for worktree in worktrees
        if str(worktree.branch or '').strip().startswith('task/') and not worktree.is_prunable
    }
    prunable_task_worktrees = {
        str(worktree.branch or '').strip()
        for worktree in worktrees
        if str(worktree.branch or '').strip().startswith('task/') and worktree.is_prunable
    }
    local_task_refs = set(_list_local_task_refs(primary_root))
    branch_names = tuple(sorted(set(active_task_worktrees) | local_task_refs))
    entries = tuple(
        _build_audit_entry(
            primary_root,
            branch_name=branch_name,
            primary_branch=status.expected_branch,
            worktree_path=active_task_worktrees.get(branch_name),
            worktree_prunable=branch_name in prunable_task_worktrees,
            current_root=status.current_root,
            executions=executions,
        )
        for branch_name in branch_names
    )
    return _TaskCloseoutAuditResult(primary_status=status, entries=entries)


def closeout_task_branch(
    root: Path,
    *,
    branch_name: object,
    current_root: Optional[Path] = None,
    target_path: Optional[Path] = None,
    archive_root: Optional[Path] = None,
    expected_primary_branch: Optional[str] = None,
    promote_release: bool = False,
    delete: bool = False,
) -> TaskBranchCloseoutResult:
    """Integrate and cleanly close out one local task branch.

    Args:
        root (Path): Repository root used to inspect and mutate local branch state.
        branch_name (object): Task branch to close out.
        current_root (Optional[Path]): Current checkout root for the caller.
        target_path (Optional[Path]): Optional integration worktree path override.
        archive_root (Optional[Path]): Optional archive root override for retired worktrees.
        expected_primary_branch (Optional[str]): Optional expected primary branch override.
        promote_release (bool): Promote the integrated branch toward release semantics when
            supported by the integration helper.
        delete (bool): Delete archived task-worktree or ref material when supported.

    Returns:
        TaskBranchCloseoutResult: Structured result for the completed task closeout.

    Raises:
        RuntimeError: If the task branch is the current checkout, is not ready for closeout, or
            other closeout preconditions fail.
    """
    normalized_branch = normalize_task_branch_name(branch_name)
    status = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
        expected_branch=expected_primary_branch,
    )
    primary_root = status.primary_worktree.path.resolve()
    prune_git_worktrees(primary_root)
    active_worktree = _find_task_worktree(primary_root, branch_name=normalized_branch)
    if active_worktree is not None and _same_path(status.current_root, active_worktree):
        message = (
            'Task closeout for {0} must run from the primary checkout or another linked worktree. '
            'The target worktree cannot remove the current checkout: {1}'
        ).format(
            normalized_branch,
            active_worktree.as_posix(),
        )
        raise RuntimeError(message)
    audit_entry = _assert_closeout_ready(
        primary_root,
        branch_name=normalized_branch,
        primary_branch=status.expected_branch,
        worktree_path=active_worktree,
        current_root=status.current_root,
    )

    integration_result = None
    landed_in_primary = audit_entry.landed_in_primary
    if not landed_in_primary:
        integration_result = integrate_task_branch(
            primary_root,
            source_branch=normalized_branch,
            current_root=status.current_root,
            target_path=target_path,
            expected_primary_branch=status.expected_branch,
            promote_release=promote_release,
            push=False,
        )
        status = integration_result.primary_status
        primary_root = status.primary_worktree.path.resolve()

    active_worktree = _find_task_worktree(primary_root, branch_name=normalized_branch)
    retirement_result = None
    archive_result = None
    if active_worktree is not None:
        retirement_result = retire_task_worktree(
            primary_root,
            branch_name=normalized_branch,
            current_root=status.current_root,
            archive_root=archive_root,
            expected_primary_branch=status.expected_branch,
            delete=delete,
        )
        final_status = retirement_result.archive_result.primary_status
    else:
        archive_result = archive_task_branch_refs(
            primary_root,
            branch_names=(normalized_branch,),
            current_root=status.current_root,
            archive_root=archive_root,
            expected_primary_branch=status.expected_branch,
            delete=delete,
        )
        final_status = archive_result.primary_status
    _record_integrated_execution_transition(
        primary_root,
        audit_entry=audit_entry,
        primary_branch=final_status.expected_branch,
    )
    return TaskBranchCloseoutResult(
        branch_name=normalized_branch,
        integration_result=integration_result,
        retirement_result=retirement_result,
        archive_result=archive_result,
        primary_status=final_status,
    )


class _TaskCloseoutAuditResult(NamedTuple):
    """Structured audit result for local task-closeout backlog.

    Attributes:
        primary_status (PrimaryWorktreeStatus): Primary-worktree status used for the audit run.
        entries (Tuple[TaskCloseoutAuditEntry, ...]): Audit rows for local task branches.
    """

    primary_status: PrimaryWorktreeStatus
    entries: Tuple[TaskCloseoutAuditEntry, ...]


# ============================================================================
# Private Helpers
# ============================================================================


def _build_audit_entry(
    root: Path,
    *,
    branch_name: str,
    primary_branch: str,
    worktree_path: Optional[Path],
    worktree_prunable: bool = False,
    current_root: Optional[Path] = None,
    executions: Optional[Dict[str, Dict[str, Any]]] = None,
) -> TaskCloseoutAuditEntry:
    """Build one task-closeout audit row.

    Args:
        root (Path): Repository root used to inspect git state.
        branch_name (str): Task branch represented by the audit row.
        primary_branch (str): Primary branch name to compare against.
        worktree_path (Optional[Path]): Active task-worktree path for the branch, when present.
        worktree_prunable (bool): Whether the task worktree is already prunable.
        current_root (Optional[Path]): Current checkout root for the caller.
        executions (Optional[Dict[str, Dict[str, Any]]]): Loaded execution registry entries keyed
            by task id.

    Returns:
        TaskCloseoutAuditEntry: Structured audit row for the task branch.
    """
    branch_exists = git_ref_exists(root, 'refs/heads/{0}'.format(branch_name))
    branch_head = _branch_head(root, branch_name=branch_name) if branch_exists else None
    effective_worktree_prunable = worktree_prunable or (
        worktree_path is not None and not worktree_path.exists()
    )
    has_active_worktree, worktree_dirty = _resolve_worktree_state(worktree_path)
    active_change_count = _count_active_openspec_changes(worktree_path)
    landed_in_primary = bool(branch_exists) and _branch_is_landed_in_primary(
        root,
        branch_name=branch_name,
        primary_branch=primary_branch,
    )
    branch_to_primary_unique_count, primary_to_branch_unique_count = _branch_divergence_counts(
        root,
        branch_exists=branch_exists,
        branch_name=branch_name,
        primary_branch=primary_branch,
    )
    task_id = task_id_from_task_branch(branch_name, strict=False)
    execution = (
        current_execution_for_task(task_id, executions=executions or {}, root=root)
        if task_id
        else None
    )
    execution_id = str((execution or {}).get('execution_id') or '').strip()
    execution_task_branch = str((execution or {}).get('task_branch') or '').strip()
    execution_disposition = str((execution or {}).get('disposition') or '').strip()
    replay_status, replay_conflict_paths, replay_failure_detail = _resolve_replay_probe(
        root,
        branch_exists=branch_exists,
        branch_name=branch_name,
        primary_branch=primary_branch,
        landed_in_primary=landed_in_primary,
        worktree_dirty=worktree_dirty,
        current_root=current_root,
    )
    reason_codes = list(
        audit_reason_codes(
            branch_exists=branch_exists,
            has_active_worktree=has_active_worktree,
            worktree_dirty=worktree_dirty,
            landed_in_primary=landed_in_primary,
            worktree_prunable=effective_worktree_prunable,
            task_id=task_id,
            execution_id=execution_id,
            execution_disposition=execution_disposition,
            execution_task_branch=execution_task_branch,
            branch_name=branch_name,
            replay_status=replay_status,
            replay_conflict_paths=replay_conflict_paths,
            replay_failure_detail=replay_failure_detail,
        )
    )
    classification, extra_reason_codes, recommended_command = classify_audit_entry(
        branch_name=branch_name,
        branch_exists=branch_exists,
        has_active_worktree=has_active_worktree,
        worktree_dirty=worktree_dirty,
        landed_in_primary=landed_in_primary,
        execution_disposition=execution_disposition,
        execution_task_branch=execution_task_branch,
        replay_status=replay_status,
    )
    if classification in ('ready_to_close', 'ready_to_retire', 'ready_to_archive_ref'):
        recommended_command = _recommended_closeout_command(branch_name)
    manual_reason_codes: Tuple[str, ...] = ()
    if worktree_dirty is True:
        manual_reason_codes = ('manual_cleanup_required',)
    closeout_review_reason_codes: Tuple[str, ...] = ()
    if not landed_in_primary and worktree_dirty is False:
        closeout_review_reason_codes = _manual_closeout_review_reason_codes(
            branch_to_primary_unique_count=branch_to_primary_unique_count,
            primary_to_branch_unique_count=primary_to_branch_unique_count,
            active_change_count=active_change_count,
        )
        if closeout_review_reason_codes:
            classification = 'review'
            recommended_command = None
    reason_codes.extend(
        _dedupe_reason_codes(extra_reason_codes, manual_reason_codes, closeout_review_reason_codes)
    )
    return TaskCloseoutAuditEntry(
        branch_name=branch_name,
        branch_head=branch_head,
        has_active_worktree=has_active_worktree,
        worktree_path=worktree_path.resolve() if worktree_path is not None else None,
        worktree_dirty=worktree_dirty,
        landed_in_primary=landed_in_primary,
        classification=classification,
        branch_to_primary_unique_count=branch_to_primary_unique_count,
        primary_to_branch_unique_count=primary_to_branch_unique_count,
        reason_codes=tuple(reason_codes),
        recommended_command=recommended_command,
        task_id=task_id,
        execution_id=execution_id,
        execution_task_branch=execution_task_branch,
        execution_disposition=execution_disposition,
        replay_status=replay_status,
        replay_conflict_paths=replay_conflict_paths,
        replay_failure_detail=replay_failure_detail,
    )


def _resolve_worktree_state(worktree_path: Optional[Path]) -> Tuple[bool, Optional[bool]]:
    """Return whether a task worktree exists and whether it is dirty.

    Args:
        worktree_path (Optional[Path]): Candidate task-worktree path.

    Returns:
        Tuple[bool, Optional[bool]]: Existence flag and dirty-state probe result.
    """
    if worktree_path is None:
        return False, None
    if not worktree_path.exists() or not worktree_path.is_dir():
        return False, None
    return True, git_is_dirty(worktree_path)


def _count_active_openspec_changes(worktree_path: Optional[Path]) -> int:
    """Count active OpenSpec change directories in one worktree.

    Args:
        worktree_path (Optional[Path]): Candidate task-worktree path.

    Returns:
        int: Number of active OpenSpec change directories in the worktree.
    """
    if worktree_path is None:
        return 0
    changes_root = worktree_path / 'openspec' / 'changes'
    if not changes_root.is_dir():
        return 0
    return sum(1 for child in changes_root.iterdir() if child.is_dir() and child.name != 'archive')


def _branch_divergence_counts(
    root: Path,
    *,
    branch_exists: bool,
    branch_name: str,
    primary_branch: str,
) -> Tuple[int, int]:
    """Return branch-vs-primary commit counts for one task branch.

    Args:
        root (Path): Repository root used to inspect git history.
        branch_exists (bool): Whether the task branch exists locally.
        branch_name (str): Task branch name to inspect.
        primary_branch (str): Primary branch name to compare against.

    Returns:
        Tuple[int, int]: Commits unique to the task branch and commits unique to primary.
    """
    if not branch_exists:
        return 0, 0
    return (
        _rev_list_count(root, older=primary_branch, newer=branch_name),
        _rev_list_count(root, older=branch_name, newer=primary_branch),
    )


def _manual_closeout_review_reason_codes(
    *,
    branch_to_primary_unique_count: int,
    primary_to_branch_unique_count: int,
    active_change_count: int,
) -> Tuple[str, ...]:
    """Return manual-review reason codes for broad or stale unlanded branches.

    Args:
        branch_to_primary_unique_count (int): Commits unique to the task branch versus primary.
        primary_to_branch_unique_count (int): Commits unique to primary versus the task branch.
        active_change_count (int): Number of active OpenSpec changes in the task worktree.

    Returns:
        Tuple[str, ...]: Reason codes that require manual closeout review.
    """
    reason_codes = []
    if active_change_count > _MAX_AUTO_CLOSEOUT_ACTIVE_CHANGES:
        reason_codes.extend(('multiple_active_changes', 'manual_scope_review_required'))
    if branch_to_primary_unique_count > _MAX_AUTO_CLOSEOUT_UNLANDED_COMMITS:
        reason_codes.extend(('high_unique_commit_count', 'manual_scope_review_required'))
    if (
        primary_to_branch_unique_count > _MAX_AUTO_CLOSEOUT_PRIMARY_DRIFT
        and branch_to_primary_unique_count > _MAX_AUTO_CLOSEOUT_PRIMARY_DRIFT_BRANCH_COMMITS
    ):
        reason_codes.extend(('high_primary_drift', 'manual_rebase_review_required'))
    return tuple(dict.fromkeys(reason_codes))


def _assert_closeout_ready(
    root: Path,
    *,
    branch_name: str,
    primary_branch: str,
    worktree_path: Optional[Path],
    current_root: Optional[Path] = None,
) -> TaskCloseoutAuditEntry:
    """Reject dirty or missing closeout targets before mutating git state.

    Args:
        root (Path): Repository root used to inspect branch and worktree state.
        branch_name (str): Task branch to validate for closeout.
        primary_branch (str): Primary branch name to compare against.
        worktree_path (Optional[Path]): Active task-worktree path for the branch, when present.
        current_root (Optional[Path]): Current checkout root for the caller.

    Returns:
        TaskCloseoutAuditEntry: Audit entry proving the branch is safe to close out.

    Raises:
        RuntimeError: If the task branch is missing, dirty, or requires manual review before
            closeout.
    """
    if not git_ref_exists(root, 'refs/heads/{0}'.format(branch_name)):
        message = 'Task branch does not exist locally: {0}'.format(branch_name)
        raise RuntimeError(message)
    if worktree_path is None:
        pass
    else:
        dirty = git_is_dirty(worktree_path)
        if dirty is None:
            message = 'Unable to determine whether task worktree is dirty: {0}'.format(
                worktree_path.as_posix()
            )
            raise RuntimeError(message)
        if dirty:
            message = (
                'Task worktree is dirty for {0}: {1}. '
                'Commit, hand off, or preserve the changes before closeout.'
            ).format(
                branch_name,
                worktree_path.as_posix(),
            )
            raise RuntimeError(message)
    audit_entry = _build_audit_entry(
        root,
        branch_name=branch_name,
        primary_branch=primary_branch,
        worktree_path=worktree_path,
        current_root=current_root,
    )
    if audit_entry.classification == 'review':
        message = (
            'Task branch requires manual review before closeout: {0}. '
            'reason_codes={1}; branch_to_primary_unique_count={2}; '
            'primary_to_branch_unique_count={3}'
        ).format(
            branch_name,
            ','.join(audit_entry.reason_codes),
            audit_entry.branch_to_primary_unique_count,
            audit_entry.primary_to_branch_unique_count,
        )
        raise RuntimeError(message)
    return audit_entry


def _list_local_task_refs(root: Path) -> Tuple[str, ...]:
    """Return local `task/*` branch refs.

    Args:
        root (Path): Repository root used to enumerate local task refs.

    Returns:
        Tuple[str, ...]: Local task branch names under `refs/heads/task/*`.

    Raises:
        RuntimeError: If git cannot enumerate local task refs.
    """
    result = run_command(
        ['git', 'for-each-ref', '--format=%(refname:short)', 'refs/heads/task'],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to list local task refs: {0}'.format(detail or 'unknown error')
        raise RuntimeError(message)
    return tuple(
        line.strip()
        for line in str(result.stdout or '').splitlines()
        if line.strip().startswith('task/')
    )


def _find_task_worktree(root: Path, *, branch_name: str) -> Optional[Path]:
    """Return the active linked worktree path for one task branch, if present.

    Args:
        root (Path): Repository root used to enumerate linked worktrees.
        branch_name (str): Task branch name to resolve.

    Returns:
        Optional[Path]: Active worktree path for the task branch, or None when absent.
    """
    for worktree in list_git_worktrees(root):
        if worktree.branch == branch_name and not worktree.is_prunable:
            return worktree.path.resolve()
    return None


def _branch_head(root: Path, *, branch_name: str) -> str:
    """Resolve one branch head SHA.

    Args:
        root (Path): Repository root used to inspect git refs.
        branch_name (str): Branch name whose HEAD should be resolved.

    Returns:
        str: Branch HEAD SHA.

    Raises:
        RuntimeError: If git cannot resolve the branch HEAD.
    """
    result = run_command(
        ['git', 'rev-parse', branch_name],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to resolve branch HEAD for {0}: {1}'.format(
            branch_name,
            detail or 'unknown error',
        )
        raise RuntimeError(message)
    return str(result.stdout or '').strip()


def _branch_is_landed_in_primary(root: Path, *, branch_name: str, primary_branch: str) -> bool:
    """Return whether the branch already landed in the primary branch.

    Args:
        root (Path): Repository root used to inspect git history.
        branch_name (str): Task branch name to inspect.
        primary_branch (str): Primary branch name to compare against.

    Returns:
        bool: True when the task branch content is already represented in primary.

    Raises:
        RuntimeError: If git cannot determine whether the branch is landed.
    """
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
    """Return whether the branch still carries patches absent from the primary branch.

    Args:
        root (Path): Repository root used to inspect git history.
        branch_name (str): Task branch name to inspect.
        primary_branch (str): Primary branch name to compare against.

    Returns:
        bool: True when the task branch still contains patches absent from primary.

    Raises:
        RuntimeError: If git cannot inspect the branch patch status.
    """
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
    return any(line.strip().startswith('+ ') for line in str(result.stdout or '').splitlines())


def _rev_list_count(root: Path, *, older: str, newer: str) -> int:
    """Return the rev-list count between two refs.

    Args:
        root (Path): Repository root used to inspect git history.
        older (str): Older ref in the comparison range.
        newer (str): Newer ref in the comparison range.

    Returns:
        int: Commit count in the `older..newer` range.

    Raises:
        RuntimeError: If git cannot count commits for the requested range.
    """
    result = run_command(
        ['git', 'rev-list', '--count', '{0}..{1}'.format(older, newer)],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
        errors='replace',
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to count commits for {0}..{1}: {2}'.format(
            older,
            newer,
            detail or 'unknown error',
        )
        raise RuntimeError(message)
    return int(str(result.stdout or '0').strip() or '0')


def _resolve_replay_probe(
    root: Path,
    *,
    branch_exists: bool,
    branch_name: str,
    primary_branch: str,
    landed_in_primary: bool,
    worktree_dirty: Optional[bool],
    current_root: Optional[Path] = None,
) -> Tuple[str, Tuple[str, ...], Optional[str]]:
    """Return replay-probe diagnostics for one task-closeout audit row.

    Args:
        root (Path): Repository root used to run the replay probe.
        branch_exists (bool): Whether the task branch exists locally.
        branch_name (str): Task branch name to probe.
        primary_branch (str): Primary branch name to compare against.
        landed_in_primary (bool): Whether the task branch is already landed in primary.
        worktree_dirty (Optional[bool]): Dirty-state probe result for the active task worktree.
        current_root (Optional[Path]): Current checkout root for the caller.

    Returns:
        Tuple[str, Tuple[str, ...], Optional[str]]: Replay status, conflict paths, and optional
            failure detail.
    """
    if not branch_exists or worktree_dirty is True or landed_in_primary:
        return '', (), None
    try:
        result = probe_task_branch_replay(
            root,
            source_branch=branch_name,
            current_root=current_root,
            expected_primary_branch=primary_branch,
        )
    except RuntimeError as exc:
        return 'error', (), str(exc)
    return (
        str(result.status or '').strip(),
        tuple(result.conflict_paths),
        result.failure_detail,
    )


def _record_integrated_execution_transition(
    root: Path,
    *,
    audit_entry: TaskCloseoutAuditEntry,
    primary_branch: str,
) -> None:
    """Persist one successful closeout transition back into execution authority.

    Args:
        root (Path): Repository root that owns the execution registry.
        audit_entry (TaskCloseoutAuditEntry): Audit row being transitioned to integrated state.
        primary_branch (str): Final primary branch name after closeout.
    """
    if not audit_entry.task_id:
        return
    record_task_closeout(
        audit_entry.task_id,
        disposition='integrated',
        task_branch=audit_entry.branch_name,
        primary_root=str(root),
        primary_expected_branch=primary_branch,
        replay_status=integrated_replay_status(
            audit_entry.replay_status,
            landed_in_primary=audit_entry.landed_in_primary,
        ),
        replay_conflict_paths=audit_entry.replay_conflict_paths,
        replay_failure_detail=str(audit_entry.replay_failure_detail or ''),
        explicit_execution_id=audit_entry.execution_id,
        registry_path=execution_registry_path(root),
        lock_path=execution_registry_lock_path(root),
        create_missing=True,
    )


def _dedupe_reason_codes(*groups: Tuple[str, ...]) -> Tuple[str, ...]:
    """Return ordered unique reason codes across one or more groups.

    Args:
        *groups (Tuple[str, ...]): One or more reason-code groups to merge.

    Returns:
        Tuple[str, ...]: Deduplicated reason codes in first-seen order.
    """
    items = []
    for group in groups:
        for raw in group:
            token = str(raw or '').strip()
            if token and token not in items:
                items.append(token)
    return tuple(items)


def _recommended_closeout_command(branch_name: str) -> str:
    """Return the canonical closeout command for one branch.

    Args:
        branch_name (str): Task branch name to close out.

    Returns:
        str: Canonical closeout command for the task branch.
    """
    return 'python -m scripts.git.closeout_task_branch {0} [--delete]'.format(branch_name)


def _same_path(left: Path, right: Path) -> bool:
    """Return whether two paths resolve to the same filesystem location.

    Args:
        left (Path): First filesystem path to compare.
        right (Path): Second filesystem path to compare.

    Returns:
        bool: True when both paths resolve to the same normalized location.
    """
    return os.path.normcase(str(left.resolve())) == os.path.normcase(str(right.resolve()))
