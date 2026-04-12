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
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_contracts.repo.transition_capsule import resolve_transition_capsule_snapshot

from di_effect_tooling.repo.task_execution_store import current_execution_for_task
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
    handoff_json_ref: str = '',
    transition_capsule: Optional[Mapping[str, object]] = None,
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
    """Persist one execution transition with the shared execution-state schema."""
    payload = {
        'task_branch': task_branch,
        'agent_id': agent_id,
        'checkout_root': checkout_root,
        'checkout_branch': checkout_branch,
        'checkout_kind': checkout_kind,
        'primary_root': primary_root,
        'primary_expected_branch': primary_expected_branch,
        'expected_checkout_root': expected_checkout_root,
        'handoff_json_ref': handoff_json_ref,
        'transition_capsule': _build_execution_transition_capsule(
            task_id=task_id,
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
            transition_capsule=transition_capsule,
        ),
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
    """Create or resume one execution record for mutable task control."""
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
    handoff_json_ref: str,
    transition_capsule: Optional[Mapping[str, object]] = None,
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
    """Persist one execution handoff update."""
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
        handoff_json_ref=handoff_json_ref,
        transition_capsule=transition_capsule,
        explicit_execution_id=explicit_execution_id,
        root=root,
        current_root=current_root,
        registry_path=registry_path,
        lock_path=lock_path,
    )
    if record is None:
        raise RuntimeError('Execution handoff unexpectedly returned no record.')
    return record


# ============================================================================
# Private Helpers
# ============================================================================


def _build_execution_transition_capsule(  # noqa: PLR0913
    *,
    task_id: str,
    disposition: str,
    task_branch: str,
    agent_id: str,
    checkout_root: str,
    checkout_branch: str,
    checkout_kind: str,
    primary_root: str,
    primary_expected_branch: str,
    expected_checkout_root: str,
    explicit_execution_id: str,
    transition_capsule: Optional[Mapping[str, object]],
) -> Dict[str, object]:
    """Return the canonical transition capsule stored for one execution update."""
    return resolve_transition_capsule_snapshot(
        {
            'transition_capsule': transition_capsule,
            'task_id': task_id,
            'agent_id': agent_id,
            'task_branch': task_branch,
            'execution_id': explicit_execution_id,
            'execution_disposition': disposition,
            'checkout_root': checkout_root,
            'checkout_branch': checkout_branch,
            'checkout_kind': checkout_kind,
            'primary_root': primary_root,
            'primary_expected_branch': primary_expected_branch,
            'expected_checkout_root': expected_checkout_root,
        }
    )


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
    """Update execution disposition when a claim is released."""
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
    """Persist one closeout-stage execution transition."""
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
