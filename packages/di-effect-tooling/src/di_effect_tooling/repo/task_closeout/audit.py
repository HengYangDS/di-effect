"""Task-closeout audit helpers.

Responsibility: classify local task branches and worktrees by closeout readiness.
Usage: import from repo helpers and scripts that need the task-closeout audit surface.
Boundary: reads git/worktree/execution state only; no git mutation or execution-record writes.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Dict
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.git.commands.graph import git_ref_is_landed
from di_effect_tooling.git.commands.refs import git_is_dirty
from di_effect_tooling.git.commands.refs import git_ref_exists
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.process.commands.results.checked import require_command_ok
from di_effect_tooling.repo.task_branch.identity import task_id_from_task_branch
from di_effect_tooling.repo.task_branch.replay_probe import probe_task_branch_replay
from di_effect_tooling.repo.task_closeout.classification import TaskExecutionAuditProjection
from di_effect_tooling.repo.task_closeout.classification import TaskReplayAuditProjection
from di_effect_tooling.repo.task_closeout.classification import audit_reason_codes
from di_effect_tooling.repo.task_closeout.classification import classify_audit_entry
from di_effect_tooling.repo.task_closeout.command_contract import task_branch_closeout_command
from di_effect_tooling.repo.task_execution.store.registry import current_execution_for_task
from di_effect_tooling.repo.task_execution.store.registry import load_executions
from di_effect_tooling.repo.task_worktree.primary.status import PrimaryWorktreeStatus
from di_effect_tooling.repo.task_worktree.primary.status import WorktreeInfo
from di_effect_tooling.repo.task_worktree.primary.status import evaluate_primary_worktree_branch
from di_effect_tooling.repo.task_worktree.primary.status import list_git_worktrees

# ============================================================================
# Types and Constants
# ============================================================================

_MAX_AUTO_CLOSEOUT_UNLANDED_COMMITS = 15
_MAX_AUTO_CLOSEOUT_PRIMARY_DRIFT = 50
_MAX_AUTO_CLOSEOUT_PRIMARY_DRIFT_BRANCH_COMMITS = 5
_MAX_AUTO_CLOSEOUT_ACTIVE_CHANGES = 1
_OPENSPEC_CHANGE_PATH_PARTS = 3

# ============================================================================
# Public API
# ============================================================================


@frozen
class TaskCloseoutAuditEntry:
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
    worktree_locked: bool = False
    worktree_lock_reason: str = ''


@frozen
class TaskCloseoutAuditResult:
    """Structured audit result for the current local task-closeout backlog."""

    primary_status: PrimaryWorktreeStatus
    entries: Tuple[TaskCloseoutAuditEntry, ...]


def audit_task_closeout(
    root: Path,
    *,
    current_root: Optional[Path] = None,
    expected_primary_branch: Optional[str] = None,
) -> TaskCloseoutAuditResult:
    """Audit local task-closeout backlog."""
    status = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
        expected_branch=expected_primary_branch,
    )
    primary_root = status.primary_worktree.path.resolve()
    executions = load_executions(root=primary_root)
    worktrees = list_git_worktrees(primary_root)
    active_task_worktrees = {
        worktree.branch: worktree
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
        build_audit_entry(
            primary_root,
            branch_name=branch_name,
            primary_branch=status.expected_branch,
            worktree_path=_worktree_path(active_task_worktrees.get(branch_name)),
            worktree_locked=_worktree_locked(active_task_worktrees.get(branch_name)),
            worktree_lock_reason=_worktree_lock_reason(active_task_worktrees.get(branch_name)),
            worktree_prunable=branch_name in prunable_task_worktrees,
            current_root=status.current_root,
            executions=executions,
        )
        for branch_name in branch_names
    )
    return TaskCloseoutAuditResult(primary_status=status, entries=entries)


def build_audit_entry(
    root: Path,
    *,
    branch_name: str,
    primary_branch: str,
    worktree_path: Optional[Path],
    worktree_locked: bool = False,
    worktree_lock_reason: str = '',
    worktree_prunable: bool = False,
    current_root: Optional[Path] = None,
    executions: Optional[Dict[str, Dict[str, Any]]] = None,
) -> TaskCloseoutAuditEntry:
    """Build one task-closeout audit row."""
    branch_exists = git_ref_exists(root, f'refs/heads/{branch_name}')
    branch_head = _branch_head(root, branch_name=branch_name) if branch_exists else None
    has_active_worktree, worktree_dirty = _resolve_worktree_state(worktree_path)
    active_change_count = _count_changed_active_openspec_changes(
        root,
        branch_exists=branch_exists,
        branch_name=branch_name,
        primary_branch=primary_branch,
    )
    landed_in_primary = bool(branch_exists) and git_ref_is_landed(
        root,
        branch_ref=branch_name,
        target_ref=primary_branch,
    )
    branch_to_primary_unique_count, primary_to_branch_unique_count = _branch_divergence_counts(
        root,
        branch_exists=branch_exists,
        branch_name=branch_name,
        primary_branch=primary_branch,
    )
    task_id = task_id_from_task_branch(branch_name, strict=False)
    execution = current_execution_for_task(task_id, executions=executions) if task_id else None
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
            worktree_locked=worktree_locked,
            landed_in_primary=landed_in_primary,
            worktree_prunable=worktree_prunable,
            execution=TaskExecutionAuditProjection(
                task_id=task_id,
                execution_id=execution_id,
                execution_disposition=execution_disposition,
                execution_task_branch=execution_task_branch,
                branch_name=branch_name,
            ),
            replay=TaskReplayAuditProjection(
                status=replay_status,
                conflict_paths=replay_conflict_paths,
                failure_detail=replay_failure_detail,
            ),
        )
    )
    classification, extra_reason_codes, recommended_command = classify_audit_entry(
        branch_name=branch_name,
        branch_exists=branch_exists,
        has_active_worktree=has_active_worktree,
        worktree_dirty=worktree_dirty,
        worktree_locked=worktree_locked,
        landed_in_primary=landed_in_primary,
        execution_disposition=execution_disposition,
        execution_task_branch=execution_task_branch,
        replay_status=replay_status,
    )
    if classification in ('ready_to_close', 'ready_to_retire', 'ready_to_archive_ref'):
        recommended_command = task_branch_closeout_command(branch_name)
    manual_reason_codes = ()
    if worktree_dirty is True:
        manual_reason_codes = ('manual_cleanup_required',)
    closeout_review_reason_codes = ()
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
        worktree_locked=bool(worktree_locked),
        worktree_lock_reason=str(worktree_lock_reason or '').strip(),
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


# ============================================================================
# Private Helpers
# ============================================================================


def _manual_closeout_review_reason_codes(
    *,
    branch_to_primary_unique_count: int,
    primary_to_branch_unique_count: int,
    active_change_count: int,
) -> Tuple[str, ...]:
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


def _worktree_path(worktree: Optional[WorktreeInfo]) -> Optional[Path]:
    if worktree is None:
        return None
    return worktree.path.resolve()


def _worktree_locked(worktree: Optional[WorktreeInfo]) -> bool:
    return bool(worktree is not None and worktree.is_locked)


def _worktree_lock_reason(worktree: Optional[WorktreeInfo]) -> str:
    if worktree is None:
        return ''
    return str(worktree.lock_reason or '').strip()


def _resolve_worktree_state(worktree_path: Optional[Path]) -> Tuple[bool, Optional[bool]]:
    if worktree_path is None:
        return False, None
    if not worktree_path.exists():
        return False, None
    return True, git_is_dirty(worktree_path)


def _count_changed_active_openspec_changes(
    root: Path,
    *,
    branch_exists: bool,
    branch_name: str,
    primary_branch: str,
) -> int:
    if not branch_exists:
        return 0
    merge_base = _merge_base(root, branch_name=branch_name, primary_branch=primary_branch)
    result = run_command(
        [
            'git',
            'diff',
            '--name-only',
            f'{merge_base}..{branch_name}',
            '--',
            'openspec/changes',
        ],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )
    require_command_ok(result, f'list changed active OpenSpec changes for {branch_name}')
    return len(_active_openspec_change_names(command_stdout(result).splitlines()))


def _merge_base(root: Path, *, branch_name: str, primary_branch: str) -> str:
    result = run_command(
        ['git', 'merge-base', primary_branch, branch_name],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )
    require_command_ok(result, f'resolve merge-base for {primary_branch} and {branch_name}')
    return command_stdout(result).strip() or primary_branch


def _active_openspec_change_names(paths: Sequence[str]) -> Set[str]:
    names: Set[str] = set()
    for raw in paths:
        path = str(raw or '').strip().replace('\\', '/')
        parts = path.split('/')
        if len(parts) < _OPENSPEC_CHANGE_PATH_PARTS:
            continue
        if parts[0] != 'openspec' or parts[1] != 'changes':
            continue
        change_name = parts[2].strip()
        if not change_name or change_name == 'archive':
            continue
        names.add(change_name)
    return names


def _branch_divergence_counts(
    root: Path,
    *,
    branch_exists: bool,
    branch_name: str,
    primary_branch: str,
) -> Tuple[int, int]:
    if not branch_exists:
        return 0, 0
    return (
        _rev_list_count(root, older=primary_branch, newer=branch_name),
        _rev_list_count(root, older=branch_name, newer=primary_branch),
    )


def _list_local_task_refs(root: Path) -> Tuple[str, ...]:
    result = run_command(
        ['git', 'for-each-ref', '--format=%(refname:short)', 'refs/heads/task'],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )
    require_command_ok(result, 'list local task refs')
    return tuple(
        line.strip()
        for line in command_stdout(result).splitlines()
        if line.strip().startswith('task/')
    )


def _branch_head(root: Path, *, branch_name: str) -> str:
    result = run_command(
        ['git', 'rev-parse', branch_name],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )
    require_command_ok(result, f'resolve branch HEAD for {branch_name}')
    return command_stdout(result).strip()


def _rev_list_count(root: Path, *, older: str, newer: str) -> int:
    result = run_command(
        ['git', 'rev-list', '--count', f'{older}..{newer}'],
        cwd=root,
        capture_output=True,
        encoding='utf-8',
    )
    require_command_ok(result, f'count commits for {older}..{newer}')
    return int(command_stdout(result).strip() or '0')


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


def _dedupe_reason_codes(*groups: Tuple[str, ...]) -> Tuple[str, ...]:
    items = []
    for group in groups:
        for raw in group:
            token = str(raw or '').strip()
            if token and token not in items:
                items.append(token)
    return tuple(items)
