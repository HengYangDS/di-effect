"""Preserved local-state promotion helpers.

Responsibility: Restore preserved dirty task state into productive task branches.
Usage: Import from CLI surfaces that recover landed dirty handoff branches back into productive work.
Boundary: Reconciles execution authority, reads task-closeout audit state, and delegates scope transfer + source retirement to dirty-task handoff helpers.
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
from di_effect_tooling.repo.handoff_branch_naming import collapse_task_handoff_branch_name
from di_effect_tooling.repo.task_closeout import TaskCloseoutAuditEntry
from di_effect_tooling.repo.task_closeout import audit_task_closeout
from di_effect_tooling.repo.task_execution import execution_registry_lock_path
from di_effect_tooling.repo.task_execution import execution_registry_path
from di_effect_tooling.repo.task_execution import record_task_closeout
from di_effect_tooling.repo.task_execution_reconcile import reconcile_task_executions
from di_effect_tooling.repo.task_worktree import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.task_worktree_retirement import TaskWorktreeRetirementResult
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import normalize_task_branch_name

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PreservedLocalStatePromotionResult',
    'promote_preserved_task_worktree',
]

# ============================================================================
# Public API
# ============================================================================


class PreservedLocalStatePromotionResult(NamedTuple):
    """Structured result for one preserved-local-state promotion."""

    source_entry: TaskCloseoutAuditEntry
    source_status: PrimaryWorktreeStatus
    source_branch: str
    source_worktree_path: Path
    task_branch: str
    worktree_path: Path
    bootstrap: TaskWorktreeBootstrapResult
    scope: DirtyWorktreeScope
    retirement_result: TaskWorktreeRetirementResult


def promote_preserved_task_worktree(
    root: Path,
    *,
    source_branch: object,
    current_root: Optional[Path] = None,
    branch_name: Optional[object] = None,
    target_path: Optional[Path] = None,
    base_ref: Optional[str] = None,
    expected_primary_branch: Optional[str] = None,
    delete: bool = False,
) -> PreservedLocalStatePromotionResult:
    """Promote preserved local state into a productive task branch and retire the source."""
    audit_result, entry = _materialize_preserved_local_state_entry(
        root,
        source_branch=source_branch,
        current_root=current_root,
        expected_primary_branch=expected_primary_branch,
    )
    target_branch = _resolve_promotion_target_branch(
        source_branch=entry.branch_name,
        requested=branch_name,
    )
    if target_branch == entry.branch_name:
        message = 'Preserved local-state promotion target must differ from the source branch: {0}'
        raise RuntimeError(message.format(entry.branch_name))
    resolved_base_ref = _resolve_promotion_base_ref(
        source_branch=entry.branch_name,
        requested=base_ref,
    )
    handoff_result = handoff_dirty_task_worktree(
        root,
        source_branch=entry.branch_name,
        current_root=current_root,
        branch_name=target_branch,
        target_path=target_path,
        base_ref=resolved_base_ref,
        expected_primary_branch=audit_result.primary_status.expected_branch,
        drop_source=True,
        retire_source=True,
        delete=delete,
    )
    retirement_result = handoff_result.retirement_result
    if retirement_result is None:
        message = 'Preserved local-state promotion did not retire the preserved source branch: {0}'
        raise RuntimeError(message.format(entry.branch_name))
    _record_promotion_transition(
        audit_entry=entry,
        task_branch=handoff_result.task_branch,
        worktree_path=handoff_result.worktree_path,
        primary_root=retirement_result.archive_result.primary_status.primary_worktree.path.resolve(),
        primary_branch=retirement_result.archive_result.primary_status.expected_branch,
    )
    return PreservedLocalStatePromotionResult(
        source_entry=entry,
        source_status=handoff_result.source_status,
        source_branch=handoff_result.source_branch,
        source_worktree_path=handoff_result.source_worktree_path,
        task_branch=handoff_result.task_branch,
        worktree_path=handoff_result.worktree_path,
        bootstrap=handoff_result.bootstrap,
        scope=handoff_result.scope,
        retirement_result=retirement_result,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _materialize_preserved_local_state_entry(
    root: Path,
    *,
    source_branch: object,
    current_root: Optional[Path],
    expected_primary_branch: Optional[str],
):
    """Return the preserved-local-state audit entry after execution reconciliation."""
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
    entry = _resolve_preserved_local_state_entry(
        audit_result.entries,
        branch_name=normalized_branch,
    )
    _require_explicit_execution_authority(entry)
    return audit_result, entry


def _resolve_preserved_local_state_entry(
    entries: Tuple[TaskCloseoutAuditEntry, ...],
    *,
    branch_name: str,
) -> TaskCloseoutAuditEntry:
    """Return the preserved-local-state audit entry for one source branch."""
    for entry in entries:
        if entry.branch_name != branch_name:
            continue
        if entry.classification == 'preserved_local_state':
            return entry
        message = (
            'Task branch {0} is not classified as preserved_local_state; current classification={1}'
        )
        raise RuntimeError(message.format(branch_name, entry.classification))
    message = 'Task branch is not present in the local task-closeout audit: {0}'
    raise RuntimeError(message.format(branch_name))


def _require_explicit_execution_authority(entry: TaskCloseoutAuditEntry) -> None:
    """Require one explicit execution projection before a mutating recovery flow proceeds."""
    if not entry.task_id:
        message = 'Task branch does not resolve to a stable task id: {0}'
        raise RuntimeError(message.format(entry.branch_name))
    if not entry.execution_id:
        message = 'Execution authority is still missing for preserved local state: {0}'
        raise RuntimeError(message.format(entry.branch_name))


def _resolve_promotion_target_branch(*, source_branch: str, requested: Optional[object]) -> str:
    """Resolve the productive task branch that receives preserved local state."""
    token = str(requested or '').strip()
    if token:
        return normalize_task_branch_name(token)
    return collapse_task_handoff_branch_name(source_branch)


def _resolve_promotion_base_ref(*, source_branch: str, requested: Optional[str]) -> str:
    """Resolve the base ref used for preserved-state promotion."""
    token = str(requested or '').strip()
    if token:
        return token
    return source_branch


def _record_promotion_transition(
    *,
    audit_entry: TaskCloseoutAuditEntry,
    task_branch: str,
    worktree_path: Path,
    primary_root: Path,
    primary_branch: str,
) -> None:
    """Persist the promoted productive execution projection."""
    record_task_closeout(
        audit_entry.task_id,
        disposition='active',
        task_branch=task_branch,
        checkout_root=str(worktree_path.resolve()),
        checkout_branch=task_branch,
        checkout_kind='linked',
        primary_root=str(primary_root.resolve()),
        primary_expected_branch=primary_branch,
        expected_checkout_root=str(worktree_path.resolve()),
        replay_status=audit_entry.replay_status,
        replay_conflict_paths=audit_entry.replay_conflict_paths,
        replay_failure_detail=str(audit_entry.replay_failure_detail or ''),
        explicit_execution_id=audit_entry.execution_id,
        registry_path=execution_registry_path(primary_root),
        lock_path=execution_registry_lock_path(primary_root),
        create_missing=True,
    )
