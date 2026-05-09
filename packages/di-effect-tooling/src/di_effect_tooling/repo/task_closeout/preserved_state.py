"""Preserved local-state promotion helpers.

Responsibility: Restore preserved dirty task state into productive task branches.
Usage: Import from CLI surfaces that recover landed dirty handoff branches back into productive work.
Boundary: Reconciles execution authority, reads task-closeout audit state, and delegates scope transfer + source retirement to dirty-task handoff helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.task_branch.handoff import collapse_task_handoff_branch_name
from di_effect_tooling.repo.task_closeout.audit import TaskCloseoutAuditEntry
from di_effect_tooling.repo.task_closeout.audit import TaskCloseoutAuditResult
from di_effect_tooling.repo.task_closeout.audit import audit_task_closeout
from di_effect_tooling.repo.task_execution.binding import task_worktree_execution_binding
from di_effect_tooling.repo.task_execution.reconcile import reconcile_task_executions
from di_effect_tooling.repo.task_execution.replay import task_execution_replay_state
from di_effect_tooling.repo.task_execution.store.registry import execution_store_paths
from di_effect_tooling.repo.task_execution.transition_context import (
    resolve_task_execution_transition_rows,
)
from di_effect_tooling.repo.task_execution.transitions import record_task_execution_state
from di_effect_tooling.repo.task_worktree.bootstrap.control import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.task_worktree.branches.identity import normalize_task_branch_name
from di_effect_tooling.repo.task_worktree.handoff.scope import DirtyWorktreeScope
from di_effect_tooling.repo.task_worktree.handoff.task import handoff_dirty_task_worktree
from di_effect_tooling.repo.task_worktree.primary.status import PrimaryWorktreeStatus
from di_effect_tooling.repo.task_worktree.retirement import TaskWorktreeRetirementResult

# ============================================================================
# Public API
# ============================================================================


@frozen
class PreservedLocalStatePromotionResult:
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
) -> Tuple[TaskCloseoutAuditResult, TaskCloseoutAuditEntry]:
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
    if not entry.task_id:
        message = 'Task branch does not resolve to a stable task id: {0}'
        raise RuntimeError(message.format(entry.branch_name))
    if not entry.execution_id:
        message = 'Execution authority is still missing for preserved local state: {0}'
        raise RuntimeError(message.format(entry.branch_name))


def _resolve_promotion_target_branch(*, source_branch: str, requested: Optional[object]) -> str:
    token = str(requested or '').strip()
    if token:
        return normalize_task_branch_name(token)
    return collapse_task_handoff_branch_name(source_branch)


def _resolve_promotion_base_ref(*, source_branch: str, requested: Optional[str]) -> str:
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
    record_task_execution_state(
        audit_entry.task_id,
        disposition='active',
        binding=task_worktree_execution_binding(
            task_branch=task_branch,
            primary_root=primary_root.resolve(),
            primary_expected_branch=primary_branch,
            worktree_path=worktree_path,
        ),
        replay=task_execution_replay_state(
            status=audit_entry.replay_status,
            conflict_paths=audit_entry.replay_conflict_paths,
            failure_detail=str(audit_entry.replay_failure_detail or ''),
        ),
        explicit_execution_id=audit_entry.execution_id,
        transitions=resolve_task_execution_transition_rows(
            audit_entry.task_id,
            root=primary_root,
        ),
        store=execution_store_paths(primary_root),
        create_missing=True,
    )
