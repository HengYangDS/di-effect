"""Closeout-contract derivation helpers.

Responsibility: derive canonical closeout-contract defaults from task and transition truth.
Usage: import from handoff write-paths and closeout read-models when capsules may be partial.
Boundary: pure in-memory derivation only; no control-plane mutation or filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_contracts.repo.transitions.capsule.normalization import (
    resolve_transition_capsule_snapshot,
)

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resolve_task_owner_surface_wip',
    'resolve_task_start_contract',
    'resolve_transition_capsule_closeout_contract',
    'task_start_contract_gaps',
    'task_start_contract_ready',
]

# ============================================================================
# Constants
# ============================================================================

_DEFAULT_INTEGRATION_DESTINATION = 'dev'
_DEFAULT_PROJECTION_POLICY = 'source-before-projection'
_KERNEL_CONVERGENCE_CLOSE_FIRST_COMMAND = (
    'di-effect test run --kernel-convergence-close-first'
)
_TASK_START_TEXT_FIELDS = (
    'owner_surface',
    'proof_closure',
    'integration_destination',
    'projection_policy',
    'rollback_boundary',
)
_TASK_START_LIST_FIELDS = ('file_manifest',)
_TASK_START_REQUIRED_FIELDS = (*_TASK_START_TEXT_FIELDS, *_TASK_START_LIST_FIELDS)
_LIVE_UNREPLAYED_EXECUTION_DISPOSITIONS = frozenset(
    ('active', 'handoff', 'preserved', 'replay_conflicted')
)
_COMMAND_PREFIXES = (
    'bash ',
    'di-effect ',
    'just ',
    'make ',
    'node ',
    'npm ',
    'pnpm ',
    'poetry ',
    'py.test',
    'pytest',
    'python ',
    'python3 ',
    'sh ',
    'tox ',
    'uv ',
    'yarn ',
    './',
    '/',
)
_KERNEL_CONVERGENCE_TOKENS = (
    'kernel-convergence',
    'task/kernel-convergence',
    '/kernel-convergence/',
    'agents/handoffs/kernel-convergence',
    'test_agents_kernel_convergence',
)

# ============================================================================
# Public API
# ============================================================================


def resolve_transition_capsule_closeout_contract(
    *,
    task: Optional[Dict[str, object]] = None,
    transition_capsule: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    """Return one transition capsule with canonical closeout-contract defaults applied."""
    resolved_task = task if isinstance(task, dict) else {}
    resolved_capsule = resolve_transition_capsule_snapshot(transition_capsule or {})
    capsule = resolved_capsule if isinstance(resolved_capsule, dict) else {}
    payload = dict(capsule)
    next_action = _normalized_text(payload.get('next_action'))
    task_branch = _resolved_task_branch(resolved_task, payload)
    _apply_transition_identity_defaults(payload, resolved_task)
    _apply_transition_branch_defaults(payload, task_branch=task_branch)
    _apply_file_manifest_defaults(payload, resolved_task)
    recovery_commands, proof_commands = _resolve_transition_commands(
        task=resolved_task,
        transition_capsule=payload,
        next_action=next_action,
    )
    if recovery_commands:
        payload['recovery_commands'] = recovery_commands
    if proof_commands:
        payload['proof_commands'] = proof_commands
    closeout_commands = _normalized_list(payload.get('closeout_commands')) or _default_closeout_commands(
        task_branch
    )
    if closeout_commands:
        payload['closeout_commands'] = closeout_commands
    _apply_spec_ref_defaults(payload, resolved_task)
    return resolve_transition_capsule_snapshot(payload)


def resolve_task_start_contract(
    *,
    task: Optional[Dict[str, object]] = None,
    transition_capsule: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    """Return one derived task start contract with readiness and gap state."""
    payload = resolve_transition_capsule_closeout_contract(
        task=task,
        transition_capsule=transition_capsule,
    )
    contract = {
        field: _normalized_text(payload.get(field)) for field in _TASK_START_TEXT_FIELDS
    }
    contract['file_manifest'] = _normalized_list(payload.get('file_manifest'))
    contract['start_gap_fields'] = _required_field_gaps(
        contract,
        text_fields=_TASK_START_TEXT_FIELDS,
        list_fields=_TASK_START_LIST_FIELDS,
    )
    contract['start_ready'] = not contract['start_gap_fields']
    return contract


def resolve_task_owner_surface_wip(
    *,
    task_id: str = '',
    task: Optional[Dict[str, object]] = None,
    tasks: Optional[Dict[str, Dict[str, object]]] = None,
    leases: Optional[Dict[str, Dict[str, object]]] = None,
    task_executions: Optional[Dict[str, Dict[str, object]]] = None,
) -> Dict[str, object]:
    """Return one owner-surface WIP-cap projection for a task candidate."""
    task_map = tasks if isinstance(tasks, dict) else {}
    lease_map = leases if isinstance(leases, dict) else {}
    execution_map = task_executions if isinstance(task_executions, dict) else {}
    resolved_task = dict(task) if isinstance(task, dict) else {}
    task_token = _normalized_text(task_id) or _normalized_text(
        resolved_task.get('id') or resolved_task.get('task_id')
    )
    if not resolved_task and task_token and isinstance(task_map.get(task_token), dict):
        resolved_task = dict(task_map.get(task_token) or {})
    owner_surface = _normalized_text(
        resolve_task_start_contract(
            task=resolved_task,
            transition_capsule=resolved_task.get('transition_capsule'),
        ).get('owner_surface')
    )
    blocking_task_ids: List[str] = []
    if owner_surface:
        for raw_other_task_id, raw_other_task in sorted(task_map.items()):
            other_task = raw_other_task if isinstance(raw_other_task, dict) else {}
            other_task_id = _normalized_text(raw_other_task_id) or _normalized_text(
                other_task.get('id') or other_task.get('task_id')
            )
            if not other_task_id or other_task_id == task_token:
                continue
            other_owner_surface = _normalized_text(
                resolve_task_start_contract(
                    task=other_task,
                    transition_capsule=other_task.get('transition_capsule'),
                ).get('owner_surface')
            )
            if other_owner_surface != owner_surface:
                continue
            if not _task_is_live_unreplayed(
                task=other_task,
                lease=lease_map.get(other_task_id),
                execution=execution_map.get(other_task_id),
            ):
                continue
            blocking_task_ids.append(other_task_id)
    return {
        'owner_surface': owner_surface,
        'wip_blocking_task_ids': blocking_task_ids,
        'wip_cap_ready': not blocking_task_ids,
    }


def task_start_contract_gaps(
    *,
    task: Optional[Dict[str, object]] = None,
    transition_capsule: Optional[Dict[str, object]] = None,
) -> List[str]:
    """Return missing start-contract fields for one task."""
    contract = resolve_task_start_contract(
        task=task,
        transition_capsule=transition_capsule,
    )
    return list(contract.get('start_gap_fields') or [])


def task_start_contract_ready(
    *,
    task: Optional[Dict[str, object]] = None,
    transition_capsule: Optional[Dict[str, object]] = None,
) -> bool:
    """Return whether one task carries a complete start contract."""
    return not task_start_contract_gaps(
        task=task,
        transition_capsule=transition_capsule,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalized_text(value: object) -> str:
    return str(value or '').strip()


def _normalized_list(value: object) -> List[str]:
    if value is None:
        return []
    raw_items = value if isinstance(value, (list, tuple)) else [value]
    items = []
    for raw in raw_items:
        token = str(raw or '').strip()
        if token and token not in items:
            items.append(token)
    return items


def _required_field_gaps(
    payload: Dict[str, object],
    *,
    text_fields: Tuple[str, ...],
    list_fields: Tuple[str, ...],
) -> List[str]:
    gaps: List[str] = []
    for field in text_fields:
        if _normalized_text(payload.get(field)):
            continue
        gaps.append(field)
    for field in list_fields:
        if _normalized_list(payload.get(field)):
            continue
        gaps.append(field)
    return gaps


def _resolved_task_branch(task: Dict[str, object], transition_capsule: Dict[str, object]) -> str:
    candidates = (
        task.get('task_branch'),
        transition_capsule.get('task_branch'),
        transition_capsule.get('checkout_branch'),
        transition_capsule.get('branch'),
    )
    for candidate in candidates:
        branch = _normalized_text(candidate)
        if branch.startswith('task/'):
            return branch
    return ''


def _default_rollback_boundary(task_branch: str) -> str:
    branch = _normalized_text(task_branch)
    return 'branch:{0}'.format(branch) if branch else ''


def _default_closeout_commands(task_branch: str) -> List[str]:
    branch = _normalized_text(task_branch)
    if not branch:
        return []
    return ['di-effect repo task-branch closeout {0} [--delete]'.format(branch)]


def _apply_transition_identity_defaults(
    payload: Dict[str, object],
    task: Dict[str, object],
) -> None:
    owner_surface = _normalized_text(payload.get('owner_surface')) or _single_transition_token(
        task,
        field='owner_surfaces',
    )
    if owner_surface:
        payload['owner_surface'] = owner_surface
    proof_closure = _normalized_text(payload.get('proof_closure')) or _single_transition_token(
        task,
        field='proof_set_ids',
    )
    if proof_closure:
        payload['proof_closure'] = proof_closure


def _apply_transition_branch_defaults(
    payload: Dict[str, object],
    *,
    task_branch: str,
) -> None:
    integration_destination = _normalized_text(
        payload.get('integration_destination')
    ) or _normalized_text(payload.get('primary_expected_branch'))
    payload['integration_destination'] = (
        integration_destination or _DEFAULT_INTEGRATION_DESTINATION
    )
    payload['projection_policy'] = _normalized_text(
        payload.get('projection_policy')
    ) or _DEFAULT_PROJECTION_POLICY
    rollback_boundary = _normalized_text(payload.get('rollback_boundary')) or _default_rollback_boundary(
        task_branch
    )
    if rollback_boundary:
        payload['rollback_boundary'] = rollback_boundary


def _apply_file_manifest_defaults(
    payload: Dict[str, object],
    task: Dict[str, object],
) -> None:
    file_manifest = _normalized_list(payload.get('file_manifest')) or _merge_unique_tokens(
        task.get('files'),
        task.get('shared_files'),
    )
    if file_manifest:
        payload['file_manifest'] = file_manifest


def _resolve_transition_commands(
    *,
    task: Dict[str, object],
    transition_capsule: Dict[str, object],
    next_action: str,
) -> Tuple[List[str], List[str]]:
    recovery_commands = _normalized_list(transition_capsule.get('recovery_commands'))
    if not recovery_commands and next_action:
        recovery_commands = [next_action]
    proof_commands = _normalized_list(transition_capsule.get('proof_commands')) or list(
        recovery_commands
    )
    if _kernel_convergence_defaults_needed(
        task=task,
        transition_capsule=transition_capsule,
        proof_commands=proof_commands,
        recovery_commands=recovery_commands,
        next_action=next_action,
    ):
        proof_commands = [_KERNEL_CONVERGENCE_CLOSE_FIRST_COMMAND]
        if not recovery_commands or _commands_mirror_next_action(recovery_commands, next_action):
            recovery_commands = list(proof_commands)
    return recovery_commands, proof_commands


def _apply_spec_ref_defaults(
    payload: Dict[str, object],
    task: Dict[str, object],
) -> None:
    spec_refs = _normalized_list(payload.get('spec_refs')) or _normalized_list(
        task.get('context_refs')
    )
    if spec_refs:
        payload['spec_refs'] = spec_refs


def _single_transition_token(task: Dict[str, object], *, field: str) -> str:
    tokens = _transition_tokens(task, field=field)
    return tokens[0] if len(tokens) == 1 else ''


def _transition_tokens(task: Dict[str, object], *, field: str) -> List[str]:
    rows = task.get('transitions')
    if not isinstance(rows, list):
        return []
    tokens = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        for token in _normalized_list(row.get(field)):
            if token in seen:
                continue
            seen.add(token)
            tokens.append(token)
    return tokens


def _merge_unique_tokens(*groups: object) -> List[str]:
    merged = []
    seen = set()
    for group in groups:
        for token in _normalized_list(group):
            if token in seen:
                continue
            seen.add(token)
            merged.append(token)
    return merged


def _task_is_live_unreplayed(
    *,
    task: Optional[Dict[str, object]],
    lease: Optional[Dict[str, object]],
    execution: Optional[Dict[str, object]],
) -> bool:
    resolved_task = task if isinstance(task, dict) else {}
    resolved_lease = lease if isinstance(lease, dict) else {}
    resolved_execution = execution if isinstance(execution, dict) else {}
    if resolved_lease and not bool(resolved_lease.get('stale')):
        return True
    if (
        _normalized_text(resolved_execution.get('disposition'))
        in _LIVE_UNREPLAYED_EXECUTION_DISPOSITIONS
    ):
        return True
    return _normalized_text(resolved_task.get('status')) == 'now'


def _kernel_convergence_defaults_needed(
    *,
    task: Dict[str, object],
    transition_capsule: Dict[str, object],
    proof_commands: List[str],
    recovery_commands: List[str],
    next_action: str,
) -> bool:
    if not _is_kernel_convergence_context(task=task, transition_capsule=transition_capsule):
        return False
    if _commands_look_executable(proof_commands):
        return False
    if not proof_commands:
        return True
    if proof_commands == recovery_commands:
        return True
    return _commands_mirror_next_action(proof_commands, next_action)


def _is_kernel_convergence_context(
    *,
    task: Dict[str, object],
    transition_capsule: Dict[str, object],
) -> bool:
    values = [
        task.get('id'),
        task.get('task_branch'),
        task.get('handoff_json_ref'),
        transition_capsule.get('subject_id'),
        transition_capsule.get('task_branch'),
        transition_capsule.get('checkout_branch'),
        transition_capsule.get('branch'),
        transition_capsule.get('proof_closure'),
    ]
    values.extend(_normalized_list(task.get('context_refs')))
    values.extend(_normalized_list(transition_capsule.get('spec_refs')))
    for value in values:
        token = _normalized_text(value).lower()
        if not token:
            continue
        for marker in _KERNEL_CONVERGENCE_TOKENS:
            if marker in token:
                return True
    return False


def _commands_mirror_next_action(commands: List[str], next_action: str) -> bool:
    action = _normalized_text(next_action)
    if not action or len(commands) != 1:
        return False
    return _normalized_text(commands[0]) == action


def _commands_look_executable(commands: List[str]) -> bool:
    if not commands:
        return False
    return all(_looks_like_command(command) for command in commands)


def _looks_like_command(command: str) -> bool:
    token = _normalized_text(command).lower()
    if not token:
        return False
    return token.startswith(_COMMAND_PREFIXES)
