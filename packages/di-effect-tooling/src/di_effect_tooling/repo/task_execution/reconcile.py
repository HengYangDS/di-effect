"""Task-execution reconciliation helpers.

Responsibility: Materialize missing execution authority from repo-local task projections.
Usage: Import from explicit repair commands and mutating repo workflows before acting on retained task state.
Boundary: Reads task-closeout audit state and writes only missing execution records under the explicit root.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.task_branch.handoff import is_task_handoff_branch_name
from di_effect_tooling.repo.task_closeout.audit import TaskCloseoutAuditEntry
from di_effect_tooling.repo.task_closeout.audit import audit_task_closeout
from di_effect_tooling.repo.task_execution.binding import task_worktree_execution_binding
from di_effect_tooling.repo.task_execution.replay import task_execution_replay_state
from di_effect_tooling.repo.task_execution.store.registry import execution_store_paths
from di_effect_tooling.repo.task_execution.transition_context import load_control_plane_task_rows
from di_effect_tooling.repo.task_execution.transition_context import (
    resolve_task_execution_transition_rows,
)
from di_effect_tooling.repo.task_execution.transitions import record_task_execution_state
from di_effect_tooling.repo.task_worktree.branches.identity import normalize_task_branch_name
from di_effect_tooling.repo.task_worktree.primary.status import PrimaryWorktreeStatus

# ============================================================================
# Public API
# ============================================================================


@frozen
class TaskExecutionReconciliationEntry:
    """Structured execution-reconciliation record for one task."""

    branch_name: str
    task_id: str
    disposition: str
    execution_id: str
    worktree_path: Optional[Path]
    classification: str


@frozen
class TaskExecutionReconciliationResult:
    """Structured result for one execution-reconciliation batch."""

    primary_status: PrimaryWorktreeStatus
    reconciled_entries: Tuple[TaskExecutionReconciliationEntry, ...]
    unchanged_entries: Tuple[TaskCloseoutAuditEntry, ...]
    blocked_entries: Tuple[TaskCloseoutAuditEntry, ...]


def reconcile_task_executions(
    root: Path,
    *,
    branch_names: Optional[Sequence[object]] = None,
    current_root: Optional[Path] = None,
    expected_primary_branch: Optional[str] = None,
) -> TaskExecutionReconciliationResult:
    """Materialize missing execution authority for local task branches."""
    audit_result = audit_task_closeout(
        root,
        current_root=current_root,
        expected_primary_branch=expected_primary_branch,
    )
    selected_entries = _select_requested_entries(
        audit_result.entries,
        branch_names=branch_names,
    )
    reconciled_entries: List[TaskExecutionReconciliationEntry] = []
    unchanged_entries: List[TaskCloseoutAuditEntry] = []
    blocked_entries: List[TaskCloseoutAuditEntry] = []
    missing_by_task = _group_missing_execution_entries(selected_entries)
    primary_root = audit_result.primary_status.primary_worktree.path.resolve()
    control_plane_tasks = load_control_plane_task_rows(
        primary_root,
        current_root=current_root,
    )
    for entry in selected_entries:
        if entry.execution_id:
            unchanged_entries.append(entry)
            continue
        if not entry.task_id or _entry_requires_manual_reconciliation(entry):
            blocked_entries.append(entry)
    for task_id, entries in missing_by_task.items():
        if any(entry in blocked_entries for entry in entries):
            continue
        selected = _select_reconciliation_candidate(entries)
        if selected is None:
            blocked_entries.extend(entry for entry in entries if entry not in blocked_entries)
            continue
        record = record_task_execution_state(
            task_id,
            disposition=_reconciled_disposition(selected),
            binding=task_worktree_execution_binding(
                task_branch=selected.branch_name,
                primary_root=primary_root,
                primary_expected_branch=audit_result.primary_status.expected_branch,
                worktree_path=selected.worktree_path,
            ),
            replay=task_execution_replay_state(
                status=selected.replay_status,
                conflict_paths=selected.replay_conflict_paths,
                failure_detail=str(selected.replay_failure_detail or ''),
            ),
            transitions=resolve_task_execution_transition_rows(
                task_id,
                control_plane_tasks=control_plane_tasks,
            ),
            store=execution_store_paths(primary_root),
            create_missing=True,
        )
        if record is None:
            message = f'Execution reconciliation unexpectedly returned no record for {task_id}.'
            raise RuntimeError(message)
        reconciled_entries.append(
            TaskExecutionReconciliationEntry(
                branch_name=selected.branch_name,
                task_id=task_id,
                disposition=str(record.get('disposition') or '').strip(),
                execution_id=str(record.get('execution_id') or '').strip(),
                worktree_path=selected.worktree_path,
                classification=selected.classification,
            )
        )
        unchanged_entries.extend(
            entry for entry in entries if entry.branch_name != selected.branch_name
        )
    return TaskExecutionReconciliationResult(
        primary_status=audit_result.primary_status,
        reconciled_entries=tuple(reconciled_entries),
        unchanged_entries=tuple(unchanged_entries),
        blocked_entries=tuple(_dedupe_entries(blocked_entries)),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _select_requested_entries(
    entries: Tuple[TaskCloseoutAuditEntry, ...],
    *,
    branch_names: Optional[Sequence[object]],
) -> Tuple[TaskCloseoutAuditEntry, ...]:
    requested = _normalize_requested_branch_names(branch_names)
    if not requested:
        return entries
    entries_by_branch = {entry.branch_name: entry for entry in entries}
    missing = [branch_name for branch_name in requested if branch_name not in entries_by_branch]
    if missing:
        message = (
            'Requested task branches are not present in the local task-closeout audit: {}'.format(
                ', '.join(missing),
            )
        )
        raise RuntimeError(message)
    return tuple(entries_by_branch[branch_name] for branch_name in requested)


def _normalize_requested_branch_names(
    branch_names: Optional[Sequence[object]],
) -> Tuple[str, ...]:
    if not branch_names:
        return ()
    normalized = []
    seen = set()
    for raw_branch in branch_names:
        token = str(raw_branch or '').strip()
        if not token:
            continue
        branch_name = normalize_task_branch_name(token)
        if branch_name in seen:
            continue
        seen.add(branch_name)
        normalized.append(branch_name)
    return tuple(normalized)


def _group_missing_execution_entries(
    entries: Tuple[TaskCloseoutAuditEntry, ...],
) -> Dict[str, List[TaskCloseoutAuditEntry]]:
    grouped: Dict[str, List[TaskCloseoutAuditEntry]] = {}
    for entry in entries:
        if entry.execution_id or not entry.task_id:
            continue
        grouped.setdefault(entry.task_id, []).append(entry)
    return grouped


def _entry_requires_manual_reconciliation(entry: TaskCloseoutAuditEntry) -> bool:
    if not entry.task_id:
        return True
    return entry.has_active_worktree and entry.worktree_dirty is None


def _select_reconciliation_candidate(
    entries: Sequence[TaskCloseoutAuditEntry],
) -> Optional[TaskCloseoutAuditEntry]:
    ranked = [(entry, _candidate_rank(entry)) for entry in entries]
    if not ranked:
        return None
    top_rank = max(rank for _, rank in ranked)
    top_entries = [entry for entry, rank in ranked if rank == top_rank]
    if len(top_entries) != 1:
        return None
    return top_entries[0]


def _candidate_rank(entry: TaskCloseoutAuditEntry) -> int:
    if entry.has_active_worktree:
        if entry.worktree_dirty is True:
            if entry.landed_in_primary and is_task_handoff_branch_name(entry.branch_name):
                return 4
            return 3
        if entry.worktree_dirty is False:
            return 2
        return -1
    if entry.landed_in_primary:
        return 0
    return 1


def _reconciled_disposition(entry: TaskCloseoutAuditEntry) -> str:
    if (
        entry.has_active_worktree
        and entry.worktree_dirty is True
        and entry.landed_in_primary
        and is_task_handoff_branch_name(entry.branch_name)
    ):
        return 'preserved'
    if entry.has_active_worktree:
        return 'active'
    if entry.landed_in_primary:
        return 'integrated'
    return 'handoff'


def _worktree_text(entry: TaskCloseoutAuditEntry) -> str:
    if entry.worktree_path is None:
        return ''
    return str(entry.worktree_path.resolve())


def _dedupe_entries(
    entries: Sequence[TaskCloseoutAuditEntry],
) -> Tuple[TaskCloseoutAuditEntry, ...]:
    deduped: List[TaskCloseoutAuditEntry] = []
    seen = set()
    for entry in entries:
        if entry.branch_name in seen:
            continue
        seen.add(entry.branch_name)
        deduped.append(entry)
    return tuple(deduped)
