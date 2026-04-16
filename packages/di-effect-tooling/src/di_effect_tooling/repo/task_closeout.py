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
from di_effect_tooling.repo.task_branch_integration import assert_primary_promotion_path_aligned
from di_effect_tooling.repo.task_branch_integration import integrate_task_branch
from di_effect_tooling.repo.task_branch_integration import normalize_submit_branch_name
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
    """Structured task-closeout classification row for one task branch."""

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
    """Structured result for one explicit task-closeout run."""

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
    """Audit local task-closeout backlog."""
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
    """Integrate and cleanly close out one local task branch."""
    normalized_branch = normalize_task_branch_name(branch_name)
    assert_primary_promotion_path_aligned(
        root,
        current_root=current_root,
        expected_primary_branch=expected_primary_branch,
    )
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
    _delete_local_submit_branch(primary_root, source_branch=normalized_branch)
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
    """Structured audit result for local task-closeout backlog."""

    primary_status: PrimaryWorktreeStatus
    entries: Tuple[TaskCloseoutAuditEntry, ...]


def _delete_local_submit_branch(root: Path, *, source_branch: str) -> None:
    """Delete one local submit branch tied to the closing task when it exists."""
    submit_branch = normalize_submit_branch_name(None, source_branch=source_branch)
    submit_ref = 'refs/heads/{0}'.format(submit_branch)
    if not git_ref_exists(root, submit_ref):
        return
    result = run_command(
        ['git', 'branch', '-D', submit_branch],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        detail = str(result.stderr or result.stdout or '').strip()
        message = 'Failed to delete local submit branch {0}: {1}'.format(
            submit_branch,
            detail or 'unknown branch deletion error',
        )
        raise RuntimeError(message)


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
    """Build one task-closeout audit row."""
    branch_exists = git_ref_exists(root, 'refs/heads/{0}'.format(branch_name))
    branch_head = _branch_head(root, branch_name=branch_name) if branch_exists else None
    has_active_worktree, worktree_dirty = _resolve_worktree_state(worktree_path)
    if worktree_path is not None and not has_active_worktree:
        worktree_prunable = True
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
            worktree_prunable=worktree_prunable,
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
    """Return whether a task worktree exists and whether it is dirty."""
    if worktree_path is None:
        return False, None
    try:
        if not worktree_path.is_dir():
            return False, None
        return True, git_is_dirty(worktree_path)
    except FileNotFoundError:
        return False, None


def _count_active_openspec_changes(worktree_path: Optional[Path]) -> int:
    """Count active OpenSpec change directories in one worktree."""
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
    """Return branch-vs-primary commit counts for one task branch."""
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
    """Return manual-review reason codes for broad or stale unlanded branches."""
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
    """Reject dirty or missing closeout targets before mutating git state."""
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
    """Return local `task/*` branch refs."""
    result = run_command(
        ['git', 'for-each-ref', '--format=%(refname:short)', 'refs/heads/task'],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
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
    """Return the active linked worktree path for one task branch, if present."""
    for worktree in list_git_worktrees(root):
        if worktree.branch == branch_name and not worktree.is_prunable:
            return worktree.path.resolve()
    return None


def _branch_head(root: Path, *, branch_name: str) -> str:
    """Resolve one branch head SHA."""
    result = run_command(
        ['git', 'rev-parse', branch_name],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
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
    """Return whether the branch already landed in the primary branch."""
    result = run_command(
        ['git', 'merge-base', '--is-ancestor', branch_name, primary_branch],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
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
    """Return whether the branch still carries patches absent from the primary branch."""
    result = run_command(
        ['git', 'cherry', primary_branch, branch_name],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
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
    """Return the rev-list count between two refs."""
    result = run_command(
        ['git', 'rev-list', '--count', '{0}..{1}'.format(older, newer)],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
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
    """Return replay-probe diagnostics for one task-closeout audit row."""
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
    """Persist one successful closeout transition back into execution authority."""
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
    """Return ordered unique reason codes across one or more groups."""
    items = []
    for group in groups:
        for raw in group:
            token = str(raw or '').strip()
            if token and token not in items:
                items.append(token)
    return tuple(items)


def _recommended_closeout_command(branch_name: str) -> str:
    """Return the canonical closeout command for one branch."""
    return 'python -m scripts.git.closeout_task_branch {0} [--delete]'.format(branch_name)


def _same_path(left: Path, right: Path) -> bool:
    """Return whether two paths resolve to the same filesystem location."""
    return os.path.normcase(str(left.resolve())) == os.path.normcase(str(right.resolve()))
