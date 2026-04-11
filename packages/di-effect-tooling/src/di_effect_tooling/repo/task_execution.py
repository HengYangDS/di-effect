"""Shared task-execution registry helpers.

Responsibility: Expose one stable task-execution authority surface for repo-local tooling.
Usage: Import from CLI, scripts, and repo workflows that mutate or inspect task execution state.
Boundary: Delegates registry storage to the shared execution store under the local control plane.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Dict
from typing import Optional
from typing import Sequence

from di_effect_tooling.repo.task_execution_store import active_execution_for_task
from di_effect_tooling.repo.task_execution_store import execution_id_for_task
from di_effect_tooling.repo.task_execution_store import execution_registry_lock_path
from di_effect_tooling.repo.task_execution_store import execution_registry_path
from di_effect_tooling.repo.task_execution_store import load_executions
from di_effect_tooling.repo.task_execution_store import upsert_task_execution_record

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'bind_task_execution',
    'active_execution_for_task',
    'current_execution_for_task',
    'execution_id_for_task',
    'execution_registry_lock_path',
    'execution_registry_path',
    'load_executions',
    'record_task_closeout',
    'record_task_execution_state',
    'record_task_handoff',
    'release_task_execution',
]

# ============================================================================
# Public API
# ============================================================================


def current_execution_for_task(
    task_id: str,
    *,
    executions: Optional[Dict[str, Dict[str, Any]]] = None,
    root: Optional[Path] = None,
    current_root: Optional[Path] = None,
    registry_path: Optional[Path] = None,
) -> Optional[Dict[str, Any]]:
    """Return the active execution for one task via the legacy helper name.

    Args:
        task_id (str): Task identifier.
        executions (Optional[Dict[str, Dict[str, Any]]]): Preloaded execution records.
        root (Optional[Path]): Repo-root override.
        current_root (Optional[Path]): Checkout-root override.
        registry_path (Optional[Path]): Execution registry path override.

    Returns:
        Optional[Dict[str, Any]]: Active execution record, if present.
    """
    return active_execution_for_task(
        task_id,
        executions=executions,
        root=root,
        current_root=current_root,
        registry_path=registry_path,
    )


def record_task_execution_state(  # noqa: PLR0913
    task_id: str,
    *,
    disposition: str,
    task_branch: str = '',
    agent_id: str = '',
    checkout_root: str = '',
    checkout_branch: str = '',
    checkout_kind: str = '',
    primary_root: str = '',
    primary_expected_branch: str = '',
    expected_checkout_root: str = '',
    handoff_ref: str = '',
    handoff_json_ref: str = '',
    handoff_next_action: str = '',
    handoff_updated: str = '',
    replay_status: str = '',
    replay_conflict_paths: Optional[Sequence[str]] = None,
    replay_failure_detail: str = '',
    explicit_execution_id: str = '',
    create_missing: bool = True,
    root: Optional[Path] = None,
    current_root: Optional[Path] = None,
    registry_path: Optional[Path] = None,
    lock_path: Optional[Path] = None,
) -> Optional[Dict[str, Any]]:
    """Persist one execution transition with the shared execution-state schema.

    Args:
        task_id (str): Task identifier.
        disposition (str): Target execution disposition.
        task_branch (str): Task branch name associated with the execution.
        agent_id (str): Agent identifier responsible for the transition.
        checkout_root (str): Checkout root where the transition happened.
        checkout_branch (str): Checkout branch where the transition happened.
        checkout_kind (str): Checkout role or kind.
        primary_root (str): Primary checkout root associated with the task.
        primary_expected_branch (str): Expected branch name for the primary checkout.
        expected_checkout_root (str): Expected linked task-worktree root.
        handoff_ref (str): Human-readable handoff reference.
        handoff_json_ref (str): Machine-readable handoff reference.
        handoff_next_action (str): Next action recorded in the handoff.
        handoff_updated (str): Handoff update timestamp.
        replay_status (str): Replay status captured during closeout.
        replay_conflict_paths (Optional[Sequence[str]]): Replay conflict paths.
        replay_failure_detail (str): Replay failure detail, if any.
        explicit_execution_id (str): Execution id to update or reuse.
        create_missing (bool): Whether a missing execution record may be created.
        root (Optional[Path]): Repo-root override.
        current_root (Optional[Path]): Checkout-root override.
        registry_path (Optional[Path]): Execution registry path override.
        lock_path (Optional[Path]): Execution registry lock path override.

    Returns:
        Optional[Dict[str, Any]]: Updated execution record, or ``None`` when creation is disabled
            and no record exists.
    """
    payload = {
        'task_branch': task_branch,
        'agent_id': agent_id,
        'checkout_root': checkout_root,
        'checkout_branch': checkout_branch,
        'checkout_kind': checkout_kind,
        'primary_root': primary_root,
        'primary_expected_branch': primary_expected_branch,
        'expected_checkout_root': expected_checkout_root,
        'handoff_ref': handoff_ref,
        'handoff_json_ref': handoff_json_ref,
        'handoff_next_action': handoff_next_action,
        'handoff_updated': handoff_updated,
        'replay_status': replay_status,
        'replay_conflict_paths': tuple(
            str(path or '').strip()
            for path in (replay_conflict_paths or ())
            if str(path or '').strip()
        ),
        'replay_failure_detail': replay_failure_detail,
    }
    return upsert_task_execution_record(
        task_id,
        explicit_execution_id=explicit_execution_id,
        disposition=disposition,
        payload=payload,
        create_missing=create_missing,
        root=root,
        current_root=current_root,
        registry_path=registry_path,
        lock_path=lock_path,
    )


def bind_task_execution(  # noqa: PLR0913
    task_id: str,
    *,
    agent_id: str,
    disposition: str,
    task_branch: str = '',
    checkout_root: str = '',
    checkout_branch: str = '',
    checkout_kind: str = '',
    primary_root: str = '',
    primary_expected_branch: str = '',
    expected_checkout_root: str = '',
    explicit_execution_id: str = '',
    root: Optional[Path] = None,
    current_root: Optional[Path] = None,
    registry_path: Optional[Path] = None,
    lock_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Create or resume one execution record for mutable task control.

    Args:
        task_id (str): Task identifier.
        agent_id (str): Agent identifier responsible for the claim.
        disposition (str): Target execution disposition.
        task_branch (str): Task branch name associated with the execution.
        checkout_root (str): Checkout root where the claim happened.
        checkout_branch (str): Checkout branch where the claim happened.
        checkout_kind (str): Checkout role or kind.
        primary_root (str): Primary checkout root associated with the task.
        primary_expected_branch (str): Expected branch name for the primary checkout.
        expected_checkout_root (str): Expected linked task-worktree root.
        explicit_execution_id (str): Execution id to update or reuse.
        root (Optional[Path]): Repo-root override.
        current_root (Optional[Path]): Checkout-root override.
        registry_path (Optional[Path]): Execution registry path override.
        lock_path (Optional[Path]): Execution registry lock path override.

    Returns:
        Dict[str, Any]: Bound execution record.

    Raises:
        RuntimeError: If the execution store unexpectedly returns no record.
    """
    record = record_task_execution_state(
        task_id,
        disposition=disposition,
        task_branch=task_branch,
        agent_id=agent_id,
        checkout_root=checkout_root,
        checkout_branch=checkout_branch,
        checkout_kind=checkout_kind,
        primary_root=primary_root,
        primary_expected_branch=primary_expected_branch,
        expected_checkout_root=expected_checkout_root,
        explicit_execution_id=explicit_execution_id,
        root=root,
        current_root=current_root,
        registry_path=registry_path,
        lock_path=lock_path,
    )
    if record is None:
        raise RuntimeError('Execution binding unexpectedly returned no record.')
    return record


def record_task_handoff(  # noqa: PLR0913
    task_id: str,
    *,
    agent_id: str,
    handoff_ref: str,
    handoff_json_ref: str,
    handoff_next_action: str,
    handoff_updated: str,
    task_branch: str = '',
    checkout_root: str = '',
    checkout_branch: str = '',
    checkout_kind: str = '',
    primary_root: str = '',
    primary_expected_branch: str = '',
    expected_checkout_root: str = '',
    explicit_execution_id: str = '',
    root: Optional[Path] = None,
    current_root: Optional[Path] = None,
    registry_path: Optional[Path] = None,
    lock_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Persist one execution handoff update.

    Args:
        task_id (str): Task identifier.
        agent_id (str): Agent identifier responsible for the handoff.
        handoff_ref (str): Human-readable handoff reference.
        handoff_json_ref (str): Machine-readable handoff reference.
        handoff_next_action (str): Next action recorded in the handoff.
        handoff_updated (str): Handoff update timestamp.
        task_branch (str): Task branch name associated with the execution.
        checkout_root (str): Checkout root where the handoff happened.
        checkout_branch (str): Checkout branch where the handoff happened.
        checkout_kind (str): Checkout role or kind.
        primary_root (str): Primary checkout root associated with the task.
        primary_expected_branch (str): Expected branch name for the primary checkout.
        expected_checkout_root (str): Expected linked task-worktree root.
        explicit_execution_id (str): Execution id to update or reuse.
        root (Optional[Path]): Repo-root override.
        current_root (Optional[Path]): Checkout-root override.
        registry_path (Optional[Path]): Execution registry path override.
        lock_path (Optional[Path]): Execution registry lock path override.

    Returns:
        Dict[str, Any]: Updated execution record containing the handoff payload.

    Raises:
        RuntimeError: If the execution store unexpectedly returns no record.
    """
    record = record_task_execution_state(
        task_id,
        disposition='handoff',
        task_branch=task_branch,
        agent_id=agent_id,
        checkout_root=checkout_root,
        checkout_branch=checkout_branch,
        checkout_kind=checkout_kind,
        primary_root=primary_root,
        primary_expected_branch=primary_expected_branch,
        expected_checkout_root=expected_checkout_root,
        handoff_ref=handoff_ref,
        handoff_json_ref=handoff_json_ref,
        handoff_next_action=handoff_next_action,
        handoff_updated=handoff_updated,
        explicit_execution_id=explicit_execution_id,
        root=root,
        current_root=current_root,
        registry_path=registry_path,
        lock_path=lock_path,
    )
    if record is None:
        raise RuntimeError('Execution handoff unexpectedly returned no record.')
    return record


def release_task_execution(
    task_id: str,
    *,
    agent_id: str,
    status: str,
    explicit_execution_id: str = '',
    root: Optional[Path] = None,
    current_root: Optional[Path] = None,
    registry_path: Optional[Path] = None,
    lock_path: Optional[Path] = None,
) -> Optional[Dict[str, Any]]:
    """Update execution disposition when a claim is released.

    Args:
        task_id (str): Task identifier.
        agent_id (str): Agent identifier releasing the claim.
        status (str): Release status that determines the closing disposition.
        explicit_execution_id (str): Execution id to update or reuse.
        root (Optional[Path]): Repo-root override.
        current_root (Optional[Path]): Checkout-root override.
        registry_path (Optional[Path]): Execution registry path override.
        lock_path (Optional[Path]): Execution registry lock path override.

    Returns:
        Optional[Dict[str, Any]]: Updated execution record, or ``None`` when no record matches.
    """
    disposition = 'sealed' if str(status or '').strip() == 'done' else 'handoff'
    return record_task_execution_state(
        task_id,
        disposition=disposition,
        agent_id=agent_id,
        explicit_execution_id=explicit_execution_id,
        create_missing=False,
        root=root,
        current_root=current_root,
        registry_path=registry_path,
        lock_path=lock_path,
    )


def record_task_closeout(  # noqa: PLR0913
    task_id: str,
    *,
    disposition: str,
    task_branch: str = '',
    checkout_root: str = '',
    checkout_branch: str = '',
    checkout_kind: str = '',
    primary_root: str = '',
    primary_expected_branch: str = '',
    expected_checkout_root: str = '',
    replay_status: str = '',
    replay_conflict_paths: Optional[Sequence[str]] = None,
    replay_failure_detail: str = '',
    explicit_execution_id: str = '',
    create_missing: bool = True,
    root: Optional[Path] = None,
    current_root: Optional[Path] = None,
    registry_path: Optional[Path] = None,
    lock_path: Optional[Path] = None,
) -> Optional[Dict[str, Any]]:
    """Persist one closeout-stage execution transition.

    Args:
        task_id (str): Task identifier.
        disposition (str): Target closeout disposition.
        task_branch (str): Task branch name associated with the execution.
        checkout_root (str): Checkout root where the closeout happened.
        checkout_branch (str): Checkout branch where the closeout happened.
        checkout_kind (str): Checkout role or kind.
        primary_root (str): Primary checkout root associated with the task.
        primary_expected_branch (str): Expected branch name for the primary checkout.
        expected_checkout_root (str): Expected linked task-worktree root.
        replay_status (str): Replay status captured during closeout.
        replay_conflict_paths (Optional[Sequence[str]]): Replay conflict paths.
        replay_failure_detail (str): Replay failure detail, if any.
        explicit_execution_id (str): Execution id to update or reuse.
        create_missing (bool): Whether a missing execution record may be created.
        root (Optional[Path]): Repo-root override.
        current_root (Optional[Path]): Checkout-root override.
        registry_path (Optional[Path]): Execution registry path override.
        lock_path (Optional[Path]): Execution registry lock path override.

    Returns:
        Optional[Dict[str, Any]]: Updated execution record, or ``None`` when creation is disabled
            and no record exists.
    """
    return record_task_execution_state(
        task_id,
        disposition=disposition,
        task_branch=task_branch,
        checkout_root=checkout_root,
        checkout_branch=checkout_branch,
        checkout_kind=checkout_kind,
        primary_root=primary_root,
        primary_expected_branch=primary_expected_branch,
        expected_checkout_root=expected_checkout_root,
        replay_status=replay_status,
        replay_conflict_paths=replay_conflict_paths,
        replay_failure_detail=replay_failure_detail,
        explicit_execution_id=explicit_execution_id,
        create_missing=create_missing,
        root=root,
        current_root=current_root,
        registry_path=registry_path,
        lock_path=lock_path,
    )
