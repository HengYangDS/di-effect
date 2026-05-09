"""Task-execution transition helpers.

Responsibility: Persist canonical task-execution transitions into the shared execution store.
Usage: Import from CLI, scripts, and repo workflows that mutate task execution state.
Boundary: Delegates registry storage to the shared execution store under the local control plane.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_contracts.repo.transitions.capsule.normalization import (
    resolve_transition_capsule_snapshot,
)
from di_effect_contracts.repo.transitions.contract.normalization import (
    normalize_transition_contract_rows,
)
from di_effect_tooling.repo.task_execution.binding import TaskExecutionBinding
from di_effect_tooling.repo.task_execution.binding import normalize_task_execution_binding
from di_effect_tooling.repo.task_execution.replay import TaskExecutionReplayState
from di_effect_tooling.repo.task_execution.replay import normalize_task_execution_replay_state
from di_effect_tooling.repo.task_execution.store.paths import TaskExecutionStorePaths
from di_effect_tooling.repo.task_execution.store.paths import normalize_task_execution_store_paths
from di_effect_tooling.repo.task_execution.store.registry import upsert_task_execution_record

# ============================================================================
# Public API
# ============================================================================


def record_task_execution_state(
    task_id: str,
    *,
    disposition: str,
    binding: Optional[TaskExecutionBinding] = None,
    handoff_json_ref: str = '',
    transition_capsule: Optional[Mapping[str, object]] = None,
    transitions: object = None,
    replay: Optional[TaskExecutionReplayState] = None,
    explicit_execution_id: str = '',
    create_missing: bool = True,
    store: Optional[TaskExecutionStorePaths] = None,
) -> Optional[Dict[str, Any]]:
    """Persist one execution transition with the shared execution-state schema."""
    normalized_binding = normalize_task_execution_binding(binding)
    normalized_replay = normalize_task_execution_replay_state(replay)
    normalized_store = normalize_task_execution_store_paths(store)
    normalized_transitions = normalize_transition_contract_rows(transitions)
    payload: Dict[str, Any] = {
        'task_branch': normalized_binding.task_branch,
        'agent_id': normalized_binding.agent_id,
        'checkout_root': normalized_binding.checkout_root,
        'checkout_branch': normalized_binding.checkout_branch,
        'checkout_kind': normalized_binding.checkout_kind,
        'primary_root': normalized_binding.primary_root,
        'primary_expected_branch': normalized_binding.primary_expected_branch,
        'expected_checkout_root': normalized_binding.expected_checkout_root,
        'handoff_json_ref': str(handoff_json_ref or '').strip(),
        'transition_capsule': _build_execution_transition_capsule(
            task_id=task_id,
            disposition=disposition,
            binding=normalized_binding,
            explicit_execution_id=explicit_execution_id,
            transition_capsule=transition_capsule,
        ),
        'replay_status': normalized_replay.status,
        'replay_conflict_paths': normalized_replay.conflict_paths,
        'replay_failure_detail': normalized_replay.failure_detail,
    }
    if transitions is not None:
        payload['transitions'] = normalized_transitions
    return upsert_task_execution_record(
        task_id,
        explicit_execution_id=explicit_execution_id,
        disposition=disposition,
        payload=payload,
        create_missing=create_missing,
        root=normalized_store.root,
        current_root=normalized_store.current_root,
        registry_path=normalized_store.registry_path,
        lock_path=normalized_store.lock_path,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _build_execution_transition_capsule(
    *,
    task_id: str,
    disposition: str,
    binding: TaskExecutionBinding,
    explicit_execution_id: str,
    transition_capsule: Optional[Mapping[str, object]],
) -> Dict[str, object]:
    return resolve_transition_capsule_snapshot(
        {
            'transition_capsule': transition_capsule,
            'task_id': task_id,
            'agent_id': binding.agent_id,
            'task_branch': binding.task_branch,
            'execution_id': explicit_execution_id,
            'execution_disposition': disposition,
            'checkout_root': binding.checkout_root,
            'checkout_branch': binding.checkout_branch,
            'checkout_kind': binding.checkout_kind,
            'primary_root': binding.primary_root,
            'primary_expected_branch': binding.primary_expected_branch,
            'expected_checkout_root': binding.expected_checkout_root,
        }
    )
