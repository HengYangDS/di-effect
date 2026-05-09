"""Closeout-contract derivation helpers.

Responsibility: derive canonical closeout-contract defaults from task and transition truth.
Usage: import from handoff write-paths and closeout read-models when capsules may be partial.
Boundary: pure in-memory derivation only; no control-plane mutation or filesystem access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_cli.control_plane.state.analysis.closeout.state import continuity_handoff_ready
from di_effect_cli.control_plane.state.analysis.execution.continuity import (
    resolve_task_continuity_snapshot,
)
from di_effect_contracts.repo.transitions.capsule.normalization import (
    resolve_transition_capsule_snapshot,
)
from di_effect_core.normalize.tokens.sequences.text import collect_text_tokens
from di_effect_core.normalize.tokens.sequences.text import text_tokens
from di_effect_core.normalize.tokens.text import text_token
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)
from di_effect_tooling.repo.task_closeout.command_contract import (
    kernel_convergence_close_first_command,
)
from di_effect_tooling.repo.task_closeout.command_contract import task_branch_closeout_command

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_INTEGRATION_DESTINATION = 'dev'
_DEFAULT_PROJECTION_POLICY = 'source-before-projection'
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
    f'{COMMAND_PLANE_PUBLIC_ENTRYPOINT} ',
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
    'control_plane/handoffs/kernel-convergence',
    'test_control_plane_kernel_convergence',
)
_KERNEL_CONVERGENCE_BRANCH = 'task/kernel-convergence'
_KERNEL_CONVERGENCE_CLOSEOUT_NEXT_ACTION = (
    f'Run {kernel_convergence_close_first_command()}, then close task/kernel-convergence into dev.'
)
_KERNEL_CONVERGENCE_CLOSEOUT_SPEC_REFS = (
    'docs/_meta/agent_directives/command_plane_convergence.json',
    'rules/agents/directives.md',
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
    next_action = text_token(payload.get('next_action'))
    task_branch = _resolved_task_branch(resolved_task, payload)
    _apply_transition_identity_defaults(payload, resolved_task)
    _apply_transition_branch_defaults(payload, task_branch=task_branch)
    _apply_file_manifest_defaults(payload, resolved_task)
    _apply_spec_ref_defaults(payload, resolved_task)
    _apply_done_kernel_convergence_closeout_defaults(
        payload,
        resolved_task,
        task_branch=task_branch,
    )
    next_action = text_token(payload.get('next_action'))
    recovery_commands, proof_commands = _resolve_transition_commands(
        task=resolved_task,
        transition_capsule=payload,
        next_action=next_action,
    )
    if recovery_commands:
        payload['recovery_commands'] = recovery_commands
    if proof_commands:
        payload['proof_commands'] = proof_commands
    closeout_commands = text_tokens(payload.get('closeout_commands')) or _default_closeout_commands(
        task_branch
    )
    if closeout_commands:
        payload['closeout_commands'] = closeout_commands
    return resolve_transition_capsule_snapshot(payload)


def resolve_transition_start_contract(
    transition_capsule: Optional[Dict[str, object]],
) -> Dict[str, object]:
    """Return one canonical task start contract from one transition-like payload."""
    payload = resolve_transition_capsule_closeout_contract(transition_capsule=transition_capsule)
    contract: Dict[str, object] = {
        field: text_token(payload.get(field)) for field in _TASK_START_TEXT_FIELDS
    }
    contract['file_manifest'] = text_tokens(payload.get('file_manifest'))
    contract['start_gap_fields'] = _required_field_gaps(
        contract,
        text_fields=_TASK_START_TEXT_FIELDS,
        list_fields=_TASK_START_LIST_FIELDS,
    )
    contract['start_ready'] = not contract['start_gap_fields']
    return contract


def resolve_task_continuity_closeout_contract(
    *,
    task: Optional[Dict[str, object]] = None,
    execution: Optional[Dict[str, object]] = None,
    root: Optional[Path] = None,
    handoffs_dir: Optional[Path] = None,
) -> Dict[str, object]:
    """Return one canonical continuity closeout contract with handoff facts."""
    resolved_task = task if isinstance(task, dict) else {}
    resolved_execution = execution if isinstance(execution, dict) else {}
    transition_capsule, handoff_json_ref = _resolved_task_continuity_sources(
        task=resolved_task,
        execution=resolved_execution,
        root=root,
        handoffs_dir=handoffs_dir,
    )
    closeout_contract = resolve_transition_capsule_closeout_contract(
        task=resolved_task,
        transition_capsule=transition_capsule,
    )
    return {
        'closeout_contract': closeout_contract,
        'handoff_json_ref': handoff_json_ref,
        'handoff_ready': continuity_handoff_ready(
            resolved_task,
            resolved_execution,
            handoff_json_ref=handoff_json_ref,
            transition_capsule=closeout_contract,
        ),
    }


def resolve_task_start_contract(
    *,
    task: Optional[Dict[str, object]] = None,
    transition_capsule: Optional[Dict[str, object]] = None,
    execution: Optional[Dict[str, object]] = None,
    root: Optional[Path] = None,
    handoffs_dir: Optional[Path] = None,
) -> Dict[str, object]:
    """Return one derived task start contract with readiness and gap state."""
    resolved_task = dict(task) if isinstance(task, dict) else {}
    if (
        isinstance(transition_capsule, dict)
        and transition_capsule
        and not isinstance(resolved_task.get('transition_capsule'), dict)
    ):
        resolved_task['transition_capsule'] = dict(transition_capsule)
    continuity = resolve_task_continuity_closeout_contract(
        task=resolved_task,
        execution=execution,
        root=root,
        handoffs_dir=handoffs_dir,
    )
    closeout_contract = continuity.get('closeout_contract')
    return resolve_transition_start_contract(
        cast(Dict[str, object], closeout_contract) if isinstance(closeout_contract, dict) else None
    )


def task_start_contract_gaps(
    *,
    task: Optional[Dict[str, object]] = None,
    transition_capsule: Optional[Dict[str, object]] = None,
    execution: Optional[Dict[str, object]] = None,
    root: Optional[Path] = None,
    handoffs_dir: Optional[Path] = None,
) -> List[str]:
    """Return missing start-contract fields for one task."""
    contract = resolve_task_start_contract(
        task=task,
        transition_capsule=transition_capsule,
        execution=execution,
        root=root,
        handoffs_dir=handoffs_dir,
    )
    return text_tokens(contract.get('start_gap_fields'))


def task_start_contract_ready(
    *,
    task: Optional[Dict[str, object]] = None,
    transition_capsule: Optional[Dict[str, object]] = None,
    execution: Optional[Dict[str, object]] = None,
    root: Optional[Path] = None,
    handoffs_dir: Optional[Path] = None,
) -> bool:
    """Return whether one task carries a complete start contract."""
    return not task_start_contract_gaps(
        task=task,
        transition_capsule=transition_capsule,
        execution=execution,
        root=root,
        handoffs_dir=handoffs_dir,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _required_field_gaps(
    payload: Dict[str, object],
    *,
    text_fields: Tuple[str, ...],
    list_fields: Tuple[str, ...],
) -> List[str]:
    gaps: List[str] = []
    for field in text_fields:
        if text_token(payload.get(field)):
            continue
        gaps.append(field)
    for field in list_fields:
        if text_tokens(payload.get(field)):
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
        branch = text_token(candidate)
        if branch.startswith('task/'):
            return branch
    return ''


def _default_rollback_boundary(task_branch: str) -> str:
    branch = text_token(task_branch)
    return f'branch:{branch}' if branch else ''


def _default_closeout_commands(task_branch: str) -> List[str]:
    branch = text_token(task_branch)
    if not branch:
        return []
    command = task_branch_closeout_command(branch)
    return [command] if command else []


def _apply_transition_identity_defaults(
    payload: Dict[str, object],
    task: Dict[str, object],
) -> None:
    owner_surface = text_token(payload.get('owner_surface')) or _single_transition_token(
        task,
        field='owner_surfaces',
    )
    if owner_surface:
        payload['owner_surface'] = owner_surface
    proof_closure = text_token(payload.get('proof_closure')) or _single_transition_token(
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
    integration_destination = text_token(payload.get('integration_destination')) or text_token(
        payload.get('primary_expected_branch')
    )
    payload['integration_destination'] = integration_destination or _DEFAULT_INTEGRATION_DESTINATION
    payload['projection_policy'] = (
        text_token(payload.get('projection_policy')) or _DEFAULT_PROJECTION_POLICY
    )
    rollback_boundary = text_token(payload.get('rollback_boundary')) or _default_rollback_boundary(
        task_branch
    )
    if rollback_boundary:
        payload['rollback_boundary'] = rollback_boundary


def _apply_file_manifest_defaults(
    payload: Dict[str, object],
    task: Dict[str, object],
) -> None:
    file_manifest = text_tokens(payload.get('file_manifest')) or collect_text_tokens(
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
    recovery_commands = text_tokens(transition_capsule.get('recovery_commands'))
    if not recovery_commands and next_action:
        recovery_commands = [next_action]
    proof_commands = text_tokens(transition_capsule.get('proof_commands')) or list(
        recovery_commands
    )
    if _kernel_convergence_defaults_needed(
        task=task,
        transition_capsule=transition_capsule,
        proof_commands=proof_commands,
        recovery_commands=recovery_commands,
        next_action=next_action,
    ):
        proof_commands = [kernel_convergence_close_first_command()]
        if not recovery_commands or _commands_mirror_next_action(recovery_commands, next_action):
            recovery_commands = list(proof_commands)
    return recovery_commands, proof_commands


def _apply_spec_ref_defaults(
    payload: Dict[str, object],
    task: Dict[str, object],
) -> None:
    spec_refs = text_tokens(payload.get('spec_refs')) or text_tokens(task.get('context_refs'))
    if spec_refs:
        payload['spec_refs'] = spec_refs


def _apply_done_kernel_convergence_closeout_defaults(
    payload: Dict[str, object],
    task: Dict[str, object],
    *,
    task_branch: str,
) -> None:
    """Complete historical done kernel-convergence handoffs from branch-level truth."""
    if not _is_done_kernel_convergence_task(task=task, task_branch=task_branch):
        return
    if not text_token(payload.get('next_action')):
        payload['next_action'] = _KERNEL_CONVERGENCE_CLOSEOUT_NEXT_ACTION
    if not text_tokens(payload.get('spec_refs')):
        payload['spec_refs'] = list(_KERNEL_CONVERGENCE_CLOSEOUT_SPEC_REFS)
    if not text_token(payload.get('owner_surface')):
        owner_surface = text_token(task.get('scope'))
        if owner_surface:
            payload['owner_surface'] = owner_surface
    if not text_token(payload.get('proof_closure')):
        payload['proof_closure'] = kernel_convergence_close_first_command()


def _is_done_kernel_convergence_task(
    *,
    task: Dict[str, object],
    task_branch: str,
) -> bool:
    return (
        text_token(task_branch) == _KERNEL_CONVERGENCE_BRANCH
        and text_token(task.get('status')) == 'done'
    )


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
        row_payload = cast(Dict[str, object], row)
        for token in text_tokens(row_payload.get(field)):
            if token in seen:
                continue
            seen.add(token)
            tokens.append(token)
    return tokens


def _resolved_task_continuity_sources(
    *,
    task: Dict[str, object],
    execution: Optional[Dict[str, object]],
    root: Optional[Path],
    handoffs_dir: Optional[Path],
) -> Tuple[Dict[str, object], str]:
    resolved_execution = execution if isinstance(execution, dict) else {}
    if root is not None:
        continuity = resolve_task_continuity_snapshot(
            task,
            root=root,
            handoffs_dir=handoffs_dir,
            execution=resolved_execution,
        )
        transition_capsule = getattr(continuity, 'transition_capsule', {})
        return (
            transition_capsule if isinstance(transition_capsule, dict) else {},
            text_token(getattr(continuity, 'handoff_json_ref', '')),
        )
    if isinstance(task.get('transition_capsule'), dict) and task.get('transition_capsule'):
        transition_capsule = resolve_transition_capsule_snapshot(task)
    elif isinstance(resolved_execution.get('transition_capsule'), dict) and resolved_execution.get(
        'transition_capsule'
    ):
        transition_capsule = resolve_transition_capsule_snapshot(resolved_execution)
    else:
        transition_capsule = {}
    return (
        transition_capsule,
        text_token(task.get('handoff_json_ref') or resolved_execution.get('handoff_json_ref')),
    )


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
    values.extend(text_tokens(task.get('context_refs')))
    values.extend(text_tokens(transition_capsule.get('spec_refs')))
    for value in values:
        token = text_token(value).lower()
        if not token:
            continue
        for marker in _KERNEL_CONVERGENCE_TOKENS:
            if marker in token:
                return True
    return False


def _commands_mirror_next_action(commands: List[str], next_action: str) -> bool:
    action = text_token(next_action)
    if not action or len(commands) != 1:
        return False
    return text_token(commands[0]) == action


def _commands_look_executable(commands: List[str]) -> bool:
    if not commands:
        return False
    return all(_looks_like_command(command) for command in commands)


def _looks_like_command(command: str) -> bool:
    token = text_token(command).lower()
    if not token:
        return False
    return token.startswith(_COMMAND_PREFIXES)
