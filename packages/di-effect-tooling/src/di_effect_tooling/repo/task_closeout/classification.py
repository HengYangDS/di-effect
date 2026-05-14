"""Task-closeout classification helpers.

Responsibility: Classify audited task-closeout state and derive stable diagnostic reason codes.
Usage: Import from task-closeout orchestration when one audit row needs semantic classification.
Boundary: Pure decision helpers only; no filesystem, git, or execution-registry mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.task_closeout.command_contract import task_branch_closeout_command
from di_effect_tooling.repo.task_closeout.command_contract import task_branch_probe_replay_command
from di_effect_tooling.repo.task_closeout.command_contract import (
    task_branch_promote_preserved_worktree_command,
)
from di_effect_tooling.repo.task_closeout.command_contract import task_worktree_handoff_command
from di_effect_tooling.repo.task_closeout.command_contract import (
    task_worktree_retire_landed_command,
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class TaskExecutionAuditProjection:
    """Stable execution projection inputs used during task-closeout reasoning."""

    task_id: str
    execution_id: str
    execution_disposition: str
    execution_task_branch: str
    branch_name: str


@frozen
class TaskReplayAuditProjection:
    """Stable replay diagnostics used during task-closeout reasoning."""

    status: str
    conflict_paths: Tuple[str, ...] = ()
    failure_detail: Optional[str] = None


def audit_reason_codes(
    *,
    branch_exists: bool,
    has_active_worktree: bool,
    worktree_dirty: Optional[bool],
    worktree_locked: bool,
    landed_in_primary: bool,
    worktree_prunable: bool,
    execution: TaskExecutionAuditProjection,
    replay: TaskReplayAuditProjection,
) -> Tuple[str, ...]:
    """Return baseline reason codes for one audited task branch."""
    reason_codes = list(_worktree_reason_codes(has_active_worktree, worktree_dirty))
    if worktree_locked:
        reason_codes.append('locked_worktree')
    if worktree_prunable:
        reason_codes.append('prunable_worktree_metadata')
    reason_codes.append('local_ref_exists' if branch_exists else 'missing_local_ref')
    reason_codes.append('landed_in_primary' if landed_in_primary else 'unlanded_in_primary')
    reason_codes.extend(
        _task_execution_reason_codes(
            task_id=execution.task_id,
            execution_id=execution.execution_id,
            execution_disposition=execution.execution_disposition,
            execution_task_branch=execution.execution_task_branch,
            branch_name=execution.branch_name,
        )
    )
    reason_codes.extend(
        _replay_reason_codes(
            replay_status=replay.status,
            replay_conflict_paths=replay.conflict_paths,
            replay_failure_detail=replay.failure_detail,
        )
    )
    return tuple(reason_codes)


def classify_audit_entry(
    *,
    branch_name: str,
    branch_exists: bool,
    has_active_worktree: bool,
    worktree_dirty: Optional[bool],
    worktree_locked: bool,
    landed_in_primary: bool,
    execution_disposition: str,
    execution_task_branch: str,
    replay_status: str,
) -> Tuple[str, Tuple[str, ...], Optional[str]]:
    """Return classification, extra reason codes, and the recommended next command."""
    if not branch_exists:
        return 'review', ('manual_repair_required',), None
    authority_review = _authority_review_classification(
        branch_name=branch_name,
        worktree_dirty=worktree_dirty,
        execution_disposition=execution_disposition,
        execution_task_branch=execution_task_branch,
    )
    if authority_review is not None:
        return authority_review
    worktree_classification = _active_worktree_classification(
        branch_name=branch_name,
        has_active_worktree=has_active_worktree,
        worktree_dirty=worktree_dirty,
        worktree_locked=worktree_locked,
        landed_in_primary=landed_in_primary,
        execution_disposition=execution_disposition,
        execution_task_branch=execution_task_branch,
    )
    if worktree_classification is not None:
        return worktree_classification
    if landed_in_primary:
        return 'ready_to_archive_ref', (), task_branch_closeout_command(branch_name)
    return _unlanded_closeout_classification(
        branch_name=branch_name,
        replay_status=replay_status,
    )


def integrated_replay_status(
    replay_status: str,
    *,
    landed_in_primary: bool,
) -> str:
    """Return the replay status that should survive a successful closeout."""
    if replay_status:
        return replay_status
    if landed_in_primary:
        return 'already_landed'
    return 'replayable'


# ============================================================================
# Private Helpers
# ============================================================================


def _worktree_reason_codes(
    has_active_worktree: bool,
    worktree_dirty: Optional[bool],
) -> Tuple[str, ...]:
    if not has_active_worktree:
        return ('ref_only',)
    if worktree_dirty is True:
        return ('active_worktree', 'dirty_worktree')
    if worktree_dirty is False:
        return ('active_worktree', 'clean_worktree')
    return ('active_worktree', 'worktree_dirty_state_unknown')


def _authority_review_classification(
    *,
    branch_name: str,
    worktree_dirty: Optional[bool],
    execution_disposition: str,
    execution_task_branch: str,
) -> Optional[Tuple[str, Tuple[str, ...], Optional[str]]]:
    if _dirty_execution_projection_conflicts(
        branch_name=branch_name,
        worktree_dirty=worktree_dirty,
        execution_disposition=execution_disposition,
        execution_task_branch=execution_task_branch,
    ):
        return (
            'review',
            ('execution_branch_projection_conflict', 'manual_execution_disposition_required'),
            None,
        )
    if worktree_dirty is True and not execution_disposition:
        return (
            'review',
            ('execution_reconciliation_required',),
            _recommended_execution_reconcile_command(branch_name),
        )
    return None


def _active_worktree_classification(
    *,
    branch_name: str,
    has_active_worktree: bool,
    worktree_dirty: Optional[bool],
    worktree_locked: bool,
    landed_in_primary: bool,
    execution_disposition: str,
    execution_task_branch: str,
) -> Optional[Tuple[str, Tuple[str, ...], Optional[str]]]:
    if not has_active_worktree:
        return None
    if worktree_locked:
        if landed_in_primary:
            return 'retained_worktree', ('retained_worktree_lock',), None
        return 'review', ('locked_unlanded_worktree', 'manual_scope_review_required'), None
    if worktree_dirty is True:
        if _is_preserved_local_state_entry(
            branch_name=branch_name,
            execution_disposition=execution_disposition,
            execution_task_branch=execution_task_branch,
        ):
            return (
                'preserved_local_state',
                ('handoff_preservation_branch', 'manual_disposition_required'),
                task_branch_promote_preserved_worktree_command(branch_name),
            )
        return (
            'active_local_state',
            ('local_state_preservation_required',),
            _recommended_active_local_state_command(
                branch_name,
                landed_in_primary=landed_in_primary,
            ),
        )
    if worktree_dirty is None:
        return 'review', ('manual_review_required',), None
    if landed_in_primary:
        return (
            'ready_to_retire',
            (),
            task_worktree_retire_landed_command(branch_name),
        )
    return None


def _unlanded_closeout_classification(
    *,
    branch_name: str,
    replay_status: str,
) -> Tuple[str, Tuple[str, ...], Optional[str]]:
    if replay_status == 'conflicted':
        return (
            'review',
            ('replay_conflict_requires_manual_resolution',),
            task_branch_probe_replay_command(branch_name),
        )
    if replay_status == 'error':
        return (
            'ready_to_close',
            ('replay_probe_failed_diagnostic_only',),
            task_branch_closeout_command(branch_name),
        )
    return 'ready_to_close', (), task_branch_closeout_command(branch_name)


def _task_execution_reason_codes(
    *,
    task_id: str,
    execution_id: str,
    execution_disposition: str,
    execution_task_branch: str,
    branch_name: str,
) -> Tuple[str, ...]:
    reason_codes = ['task_identity_bound' if task_id else 'task_identity_missing']
    if not execution_id:
        reason_codes.append('execution_missing')
        return tuple(reason_codes)
    reason_codes.append('execution_bound')
    if execution_disposition:
        reason_codes.append(f'execution_{execution_disposition}')
    if execution_task_branch:
        reason_codes.append(
            'execution_branch_matches'
            if execution_task_branch == branch_name
            else 'execution_branch_projection_mismatch'
        )
    return tuple(reason_codes)


def _replay_reason_codes(
    *,
    replay_status: str,
    replay_conflict_paths: Tuple[str, ...],
    replay_failure_detail: Optional[str],
) -> Tuple[str, ...]:
    if not replay_status:
        return ()
    reason_codes = [f'replay_{replay_status}']
    if replay_conflict_paths:
        reason_codes.append('replay_conflict_paths_present')
    if str(replay_failure_detail or '').strip():
        reason_codes.append('replay_failure_detail_present')
    return tuple(reason_codes)


def _dirty_execution_projection_conflicts(
    *,
    branch_name: str,
    worktree_dirty: Optional[bool],
    execution_disposition: str,
    execution_task_branch: str,
) -> bool:
    if worktree_dirty is not True:
        return False
    if not execution_disposition or not execution_task_branch:
        return False
    if execution_task_branch == branch_name:
        return False
    return execution_disposition in ('active', 'handoff', 'preserved', 'replay_conflicted')


def _is_preserved_local_state_entry(
    *,
    branch_name: str,
    execution_disposition: str,
    execution_task_branch: str,
) -> bool:
    return execution_disposition == 'preserved' and execution_task_branch == branch_name


def _recommended_active_local_state_command(branch_name: str, *, landed_in_primary: bool) -> str:
    if landed_in_primary:
        return task_branch_closeout_command(branch_name)
    return task_worktree_handoff_command(branch_name)


def _recommended_execution_reconcile_command(branch_name: str) -> str:
    return build_command_plane_tool_text('repo.task-branch.reconcile-executions', branch_name)
