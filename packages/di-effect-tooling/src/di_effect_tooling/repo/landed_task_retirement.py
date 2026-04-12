"""Landed task-retirement helpers.

Responsibility: Retire landed active task worktrees through one canonical local-only surface.
Usage: Import from CLI surfaces that retire clean landed worktrees or preserve dirty local state before source retirement.
Boundary: Reconciles execution authority, reads task-closeout audit state, and delegates worktree cleanup to handoff + retirement helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import NamedTuple
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.dirty_worktree_handoff import DirtyWorktreeScope
from di_effect_tooling.repo.dirty_worktree_handoff import handoff_dirty_task_worktree
from di_effect_tooling.repo.task_closeout import TaskCloseoutAuditEntry
from di_effect_tooling.repo.task_closeout import audit_task_closeout
from di_effect_tooling.repo.task_execution import execution_registry_lock_path
from di_effect_tooling.repo.task_execution import execution_registry_path
from di_effect_tooling.repo.task_execution import record_task_closeout
from di_effect_tooling.repo.task_execution_reconcile import reconcile_task_executions
from di_effect_tooling.repo.task_worktree import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.task_worktree_retirement import TaskWorktreeRetirementResult
from di_effect_tooling.repo.task_worktree_retirement import retire_task_worktree
from di_effect_tooling.repo.worktree_runtime import normalize_task_branch_name

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'LandedTaskWorktreeRetirementResult',
    'retire_landed_task_worktree',
]

# ============================================================================
# Public API
# ============================================================================


class LandedTaskWorktreeRetirementResult(NamedTuple):
    """Structured result for one landed-task retirement cycle."""

    source_entry: TaskCloseoutAuditEntry
    retirement_result: TaskWorktreeRetirementResult
    preserved_branch: str = ''
    preserved_worktree_path: Optional[Path] = None
    bootstrap: Optional[TaskWorktreeBootstrapResult] = None
    scope: Optional[DirtyWorktreeScope] = None


def retire_landed_task_worktree(
    root: Path,
    *,
    source_branch: object,
    current_root: Optional[Path] = None,
    expected_primary_branch: Optional[str] = None,
    delete: bool = False,
) -> LandedTaskWorktreeRetirementResult:
    """Retire one landed active task worktree, preserving dirty state when necessary."""
    audit_result, entry = _materialize_landed_task_entry(
        root,
        source_branch=source_branch,
        current_root=current_root,
        expected_primary_branch=expected_primary_branch,
    )
    if entry.worktree_dirty is True:
        handoff_result = handoff_dirty_task_worktree(
            root,
            source_branch=entry.branch_name,
            current_root=current_root,
            expected_primary_branch=audit_result.primary_status.expected_branch,
            drop_source=True,
            retire_source=True,
            delete=delete,
        )
        retirement_result = handoff_result.retirement_result
        if retirement_result is None:
            message = 'Landed task retirement did not retire the source task worktree: {0}'
            raise RuntimeError(message.format(entry.branch_name))
        _record_transition(
            audit_entry=entry,
            disposition='preserved',
            task_branch=handoff_result.task_branch,
            worktree_path=handoff_result.worktree_path,
            primary_root=retirement_result.archive_result.primary_status.primary_worktree.path.resolve(),
            primary_branch=retirement_result.archive_result.primary_status.expected_branch,
            replay_status=entry.replay_status,
        )
        return LandedTaskWorktreeRetirementResult(
            source_entry=entry,
            retirement_result=retirement_result,
            preserved_branch=handoff_result.task_branch,
            preserved_worktree_path=handoff_result.worktree_path,
            bootstrap=handoff_result.bootstrap,
            scope=handoff_result.scope,
        )
    retirement_result = retire_task_worktree(
        root,
        branch_name=entry.branch_name,
        current_root=current_root,
        expected_primary_branch=audit_result.primary_status.expected_branch,
        delete=delete,
    )
    _record_transition(
        audit_entry=entry,
        disposition='integrated',
        task_branch=entry.branch_name,
        worktree_path=None,
        primary_root=retirement_result.archive_result.primary_status.primary_worktree.path.resolve(),
        primary_branch=retirement_result.archive_result.primary_status.expected_branch,
        replay_status=entry.replay_status or 'already_landed',
    )
    return LandedTaskWorktreeRetirementResult(
        source_entry=entry,
        retirement_result=retirement_result,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _materialize_landed_task_entry(
    root: Path,
    *,
    source_branch: object,
    current_root: Optional[Path],
    expected_primary_branch: Optional[str],
):
    """Return the landed-task audit entry after execution reconciliation."""
    normalized_branch = normalize_task_branch_name(source_branch)
    reconciliation = reconcile_task_executions(
        root,
        branch_names=(normalized_branch,),
        current_root=current_root,
        expected_primary_branch=expected_primary_branch,
    )
    blocked = next(
        (item for item in reconciliation.blocked_entries if item.branch_name == normalized_branch),
        None,
    )
    if blocked is not None:
        message = (
            'Execution authority could not be materialized for {0}; current classification={1}'
        )
        raise RuntimeError(message.format(normalized_branch, blocked.classification))
    audit_result = audit_task_closeout(
        root,
        current_root=current_root,
        expected_primary_branch=expected_primary_branch,
    )
    entry = _resolve_landed_task_entry(
        audit_result.entries,
        branch_name=normalized_branch,
    )
    _require_explicit_execution_authority(entry)
    return audit_result, entry


def _resolve_landed_task_entry(
    entries: Tuple[TaskCloseoutAuditEntry, ...],
    *,
    branch_name: str,
) -> TaskCloseoutAuditEntry:
    """Return the landed active-worktree audit entry for one source branch."""
    for entry in entries:
        if entry.branch_name != branch_name:
            continue
        if entry.classification == 'ready_to_retire':
            return entry
        if entry.classification == 'active_local_state' and entry.landed_in_primary:
            return entry
        message = (
            'Task branch {0} is not eligible for landed retirement; current classification={1}'
        )
        raise RuntimeError(message.format(branch_name, entry.classification))
    message = 'Task branch is not present in the local task-closeout audit: {0}'
    raise RuntimeError(message.format(branch_name))


def _require_explicit_execution_authority(entry: TaskCloseoutAuditEntry) -> None:
    """Require one explicit execution projection before landed retirement proceeds."""
    if not entry.task_id:
        message = 'Task branch does not resolve to a stable task id: {0}'
        raise RuntimeError(message.format(entry.branch_name))
    if not entry.execution_id:
        message = 'Execution authority is still missing for landed task retirement: {0}'
        raise RuntimeError(message.format(entry.branch_name))


def _record_transition(
    *,
    audit_entry: TaskCloseoutAuditEntry,
    disposition: str,
    task_branch: str,
    worktree_path: Optional[Path],
    primary_root: Path,
    primary_branch: str,
    replay_status: str,
) -> None:
    """Persist the post-retirement execution projection."""
    checkout_root = ''
    checkout_branch = ''
    checkout_kind = ''
    expected_checkout_root = ''
    if worktree_path is not None:
        checkout_root = str(worktree_path.resolve())
        checkout_branch = task_branch
        checkout_kind = 'linked'
        expected_checkout_root = str(worktree_path.resolve())
    record_task_closeout(
        audit_entry.task_id,
        disposition=disposition,
        task_branch=task_branch,
        checkout_root=checkout_root,
        checkout_branch=checkout_branch,
        checkout_kind=checkout_kind,
        primary_root=str(primary_root.resolve()),
        primary_expected_branch=primary_branch,
        expected_checkout_root=expected_checkout_root,
        replay_status=replay_status,
        replay_conflict_paths=audit_entry.replay_conflict_paths,
        replay_failure_detail=str(audit_entry.replay_failure_detail or ''),
        explicit_execution_id=audit_entry.execution_id,
        registry_path=execution_registry_path(primary_root),
        lock_path=execution_registry_lock_path(primary_root),
        create_missing=True,
    )
