"""Task-closeout execution helpers.

Responsibility: integrate task branches and retire or archive their local worktree state.
Usage: import from repo helpers and scripts that execute explicit task-closeout flows.
Boundary: may mutate git/worktree state and execution authority only through tracked helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.git.commands.refs import git_is_dirty
from di_effect_tooling.git.commands.refs import git_ref_exists
from di_effect_tooling.repo.task_branch.archive import TaskBranchRefArchiveBatchResult
from di_effect_tooling.repo.task_branch.archive import archive_task_branch_refs
from di_effect_tooling.repo.task_branch.integration.workflow import TaskBranchIntegrationResult
from di_effect_tooling.repo.task_branch.integration.workflow import integrate_task_branch
from di_effect_tooling.repo.task_closeout.audit import TaskCloseoutAuditEntry
from di_effect_tooling.repo.task_closeout.audit import build_audit_entry
from di_effect_tooling.repo.task_closeout.classification import integrated_replay_status
from di_effect_tooling.repo.task_closeout.command_contract import (
    task_branch_promote_preserved_worktree_command,
)
from di_effect_tooling.repo.task_execution.binding import task_worktree_execution_binding
from di_effect_tooling.repo.task_execution.replay import task_execution_replay_state
from di_effect_tooling.repo.task_execution.store.registry import execution_store_paths
from di_effect_tooling.repo.task_execution.store.registry import load_executions
from di_effect_tooling.repo.task_execution.transition_context import (
    resolve_task_execution_transition_rows,
)
from di_effect_tooling.repo.task_execution.transitions import record_task_execution_state
from di_effect_tooling.repo.task_worktree.bootstrap.control import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.task_worktree.branches.identity import normalize_task_branch_name
from di_effect_tooling.repo.task_worktree.handoff.scope import DirtyWorktreeScope
from di_effect_tooling.repo.task_worktree.handoff.task import handoff_dirty_task_worktree
from di_effect_tooling.repo.task_worktree.primary.repair import prune_git_worktrees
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
class TaskBranchCloseoutResult:
    """Structured result for one explicit task-closeout run."""

    branch_name: str
    integration_result: Optional[TaskBranchIntegrationResult]
    retirement_result: Optional[TaskWorktreeRetirementResult]
    archive_result: Optional[TaskBranchRefArchiveBatchResult]
    primary_status: PrimaryWorktreeStatus
    preserved_branch: str = ''
    preserved_worktree_path: Optional[Path] = None
    bootstrap: Optional[TaskWorktreeBootstrapResult] = None
    scope: Optional[DirtyWorktreeScope] = None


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
    status = evaluate_primary_worktree_branch(
        root,
        current_root=current_root,
        expected_branch=expected_primary_branch,
    )
    primary_root = status.primary_worktree.path.resolve()
    prune_git_worktrees(primary_root)
    active_worktree_info = find_active_branch_worktree(
        list_git_worktrees(primary_root),
        normalized_branch,
    )
    active_worktree = active_worktree_info.path.resolve() if active_worktree_info else None
    if active_worktree is not None and same_path(status.current_root, active_worktree):
        message = (
            f'Task closeout for {normalized_branch} must run from the primary checkout or another linked worktree. '
            f'The target worktree cannot remove the current checkout: {active_worktree.as_posix()}'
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

    active_worktree_info = find_active_branch_worktree(
        list_git_worktrees(primary_root),
        normalized_branch,
    )
    active_worktree = active_worktree_info.path.resolve() if active_worktree_info else None
    retirement_result = None
    archive_result = None
    preserved_branch = ''
    preserved_worktree_path = None
    bootstrap = None
    scope = None
    if active_worktree is not None:
        if audit_entry.worktree_dirty is True and audit_entry.landed_in_primary:
            handoff_result = handoff_dirty_task_worktree(
                primary_root,
                source_branch=normalized_branch,
                current_root=status.current_root,
                archive_root=archive_root,
                expected_primary_branch=status.expected_branch,
                drop_source=True,
                retire_source=True,
                delete=delete,
            )
            retirement_result = handoff_result.retirement_result
            if retirement_result is None:
                message = 'Task closeout did not retire the landed source worktree: {0}'
                raise RuntimeError(message.format(normalized_branch))
            final_status = retirement_result.archive_result.primary_status
            preserved_branch = handoff_result.task_branch
            preserved_worktree_path = handoff_result.worktree_path
            bootstrap = handoff_result.bootstrap
            scope = handoff_result.scope
        else:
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
    _record_closeout_execution_transition(
        primary_root,
        audit_entry=audit_entry,
        primary_branch=final_status.expected_branch,
        task_branch=preserved_branch or audit_entry.branch_name,
        worktree_path=preserved_worktree_path,
        disposition=('preserved' if preserved_branch else 'integrated'),
    )
    return TaskBranchCloseoutResult(
        branch_name=normalized_branch,
        integration_result=integration_result,
        retirement_result=retirement_result,
        archive_result=archive_result,
        primary_status=final_status,
        preserved_branch=preserved_branch,
        preserved_worktree_path=preserved_worktree_path,
        bootstrap=bootstrap,
        scope=scope,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _assert_closeout_ready(
    root: Path,
    *,
    branch_name: str,
    primary_branch: str,
    worktree_path: Optional[Path],
    current_root: Optional[Path] = None,
) -> TaskCloseoutAuditEntry:
    if not git_ref_exists(root, f'refs/heads/{branch_name}'):
        message = f'Task branch does not exist locally: {branch_name}'
        raise RuntimeError(message)
    executions = load_executions(root=root)
    dirty = None
    if worktree_path is not None:
        dirty = git_is_dirty(worktree_path)
        if dirty is None:
            message = (
                f'Unable to determine whether task worktree is dirty: {worktree_path.as_posix()}'
            )
            raise RuntimeError(message)
    audit_entry = build_audit_entry(
        root,
        branch_name=branch_name,
        primary_branch=primary_branch,
        worktree_path=worktree_path,
        current_root=current_root,
        executions=executions,
    )
    if _should_reconcile_closeout_entry(audit_entry):
        _reconcile_closeout_execution_authority(
            root,
            branch_name=branch_name,
            current_root=current_root,
            expected_primary_branch=primary_branch,
        )
        executions = load_executions(root=root)
        audit_entry = build_audit_entry(
            root,
            branch_name=branch_name,
            primary_branch=primary_branch,
            worktree_path=worktree_path,
            current_root=current_root,
            executions=executions,
        )
    if audit_entry.classification == 'review':
        message = (
            'Task branch requires manual review before closeout: {}. '
            'reason_codes={}; branch_to_primary_unique_count={}; '
            'primary_to_branch_unique_count={}'
        ).format(
            branch_name,
            ','.join(audit_entry.reason_codes),
            audit_entry.branch_to_primary_unique_count,
            audit_entry.primary_to_branch_unique_count,
        )
        raise RuntimeError(message)
    if audit_entry.classification == 'preserved_local_state':
        message = (
            'Task branch requires preserved-state promotion before closeout: {}. Use {}.'
        ).format(
            branch_name,
            audit_entry.recommended_command
            or task_branch_promote_preserved_worktree_command(branch_name),
        )
        raise RuntimeError(message)
    if dirty:
        message = (
            f'Task worktree is dirty for {branch_name}: {worktree_path.as_posix() if worktree_path is not None else branch_name}. '
            'Commit, hand off, or preserve the changes before closeout.'
        )
        if audit_entry.landed_in_primary and audit_entry.classification == 'active_local_state':
            return audit_entry
        raise RuntimeError(message)
    return audit_entry


def _record_closeout_execution_transition(
    root: Path,
    *,
    audit_entry: TaskCloseoutAuditEntry,
    primary_branch: str,
    task_branch: str,
    worktree_path: Optional[Path],
    disposition: str,
) -> None:
    if not audit_entry.task_id:
        return
    record_task_execution_state(
        audit_entry.task_id,
        disposition=disposition,
        binding=task_worktree_execution_binding(
            task_branch=task_branch,
            primary_root=root,
            primary_expected_branch=primary_branch,
            worktree_path=worktree_path,
        ),
        replay=task_execution_replay_state(
            status=integrated_replay_status(
                audit_entry.replay_status,
                landed_in_primary=audit_entry.landed_in_primary,
            ),
            conflict_paths=audit_entry.replay_conflict_paths,
            failure_detail=str(audit_entry.replay_failure_detail or ''),
        ),
        explicit_execution_id=audit_entry.execution_id,
        transitions=resolve_task_execution_transition_rows(
            audit_entry.task_id,
            root=root,
        ),
        store=execution_store_paths(root),
        create_missing=True,
    )


def _should_reconcile_closeout_entry(audit_entry: TaskCloseoutAuditEntry) -> bool:
    return (
        audit_entry.execution_id == ''
        and audit_entry.landed_in_primary
        and audit_entry.worktree_dirty is True
        and audit_entry.classification == 'review'
        and 'execution_reconciliation_required' in audit_entry.reason_codes
    )


def _reconcile_closeout_execution_authority(
    root: Path,
    *,
    branch_name: str,
    current_root: Optional[Path],
    expected_primary_branch: str,
) -> None:
    from di_effect_tooling.repo.task_execution.reconcile import reconcile_task_executions

    reconcile_task_executions(
        root,
        branch_names=(branch_name,),
        current_root=current_root,
        expected_primary_branch=expected_primary_branch,
    )
