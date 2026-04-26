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

from di_effect_contracts.repo.transitions.capsule.normalization import (
    resolve_transition_capsule_snapshot,
)

# ============================================================================
# Exports
# ============================================================================

__all__ = ['resolve_transition_capsule_closeout_contract']

# ============================================================================
# Constants
# ============================================================================

_DEFAULT_INTEGRATION_DESTINATION = 'dev'
_DEFAULT_PROJECTION_POLICY = 'source-before-projection'
_KERNEL_CONVERGENCE_CLOSE_FIRST_COMMAND = (
    'di-effect test run --kernel-convergence-close-first'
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
    owner_surface = _normalized_text(payload.get('owner_surface')) or _single_transition_token(
        resolved_task,
        field='owner_surfaces',
    )
    if owner_surface:
        payload['owner_surface'] = owner_surface
    proof_closure = _normalized_text(payload.get('proof_closure')) or _single_transition_token(
        resolved_task,
        field='proof_set_ids',
    )
    if proof_closure:
        payload['proof_closure'] = proof_closure
    integration_destination = _normalized_text(
        payload.get('integration_destination')
    ) or _normalized_text(payload.get('primary_expected_branch'))
    if not integration_destination:
        integration_destination = _DEFAULT_INTEGRATION_DESTINATION
    payload['integration_destination'] = integration_destination
    payload['projection_policy'] = _normalized_text(
        payload.get('projection_policy')
    ) or _DEFAULT_PROJECTION_POLICY
    rollback_boundary = _normalized_text(payload.get('rollback_boundary')) or _default_rollback_boundary(
        task_branch
    )
    if rollback_boundary:
        payload['rollback_boundary'] = rollback_boundary
    file_manifest = _normalized_list(payload.get('file_manifest')) or _merge_unique_tokens(
        resolved_task.get('files'),
        resolved_task.get('shared_files'),
    )
    if file_manifest:
        payload['file_manifest'] = file_manifest
    recovery_commands = _normalized_list(payload.get('recovery_commands'))
    if not recovery_commands and next_action:
        recovery_commands = [next_action]
    proof_commands = _normalized_list(payload.get('proof_commands'))
    if not proof_commands:
        proof_commands = list(recovery_commands)
    if _kernel_convergence_defaults_needed(
        task=resolved_task,
        transition_capsule=payload,
        proof_commands=proof_commands,
        recovery_commands=recovery_commands,
        next_action=next_action,
    ):
        proof_commands = [_KERNEL_CONVERGENCE_CLOSE_FIRST_COMMAND]
        if not recovery_commands or _commands_mirror_next_action(recovery_commands, next_action):
            recovery_commands = list(proof_commands)
    if recovery_commands:
        payload['recovery_commands'] = recovery_commands
    if proof_commands:
        payload['proof_commands'] = proof_commands
    closeout_commands = _normalized_list(payload.get('closeout_commands'))
    if not closeout_commands:
        closeout_commands = _default_closeout_commands(task_branch)
    if closeout_commands:
        payload['closeout_commands'] = closeout_commands
    spec_refs = _normalized_list(payload.get('spec_refs')) or _normalized_list(
        resolved_task.get('context_refs')
    )
    if spec_refs:
        payload['spec_refs'] = spec_refs
    return resolve_transition_capsule_snapshot(payload)


# ============================================================================
# Private Helpers
# ============================================================================


def _normalized_text(value: object) -> str:
    return str(value or '').strip()


def _normalized_list(value: object) -> List[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        raw_items = value
    else:
        raw_items = [value]
    items = []
    for raw in raw_items:
        token = str(raw or '').strip()
        if token and token not in items:
            items.append(token)
    return items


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
