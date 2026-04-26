"""Task handoff capsule helpers.

Responsibility: build, validate, and render task handoff capsule payloads.
Usage: import from task handoff command orchestration when persisting or verifying handoff artifacts.
Boundary: pure payload shaping only; file IO and control-plane mutation live in sibling commands.
"""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace
from typing import Dict
from typing import List

from di_effect_cli.agents.core.time import now_ts
from di_effect_cli.agents.core.worktree import canonical_checkout_metadata
from di_effect_cli.agents.state.analysis.closeout_contract import (
    resolve_transition_capsule_closeout_contract,
)
from di_effect_contracts.repo.transitions.capsule.build import build_transition_capsule
from di_effect_contracts.repo.transitions.capsule.fields import TRANSITION_CAPSULE_LIST_FIELDS
from di_effect_contracts.repo.transitions.capsule.normalization import (
    resolve_transition_capsule_snapshot,
)
from di_effect_contracts.repo.transitions.capsule.queries import transition_capsule_closeout_gaps

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_handoff_payload',
    'handoff_closeout_error',
    'handoff_contract_field_mismatch',
    'render_handoff_markdown',
]

# ============================================================================
# Constants
# ============================================================================

_HANDOFF_CLOSEOUT_DETAIL = (
    'Provide the missing handoff flags or tighten the task transitions/files so the closeout '
    'contract can be derived.'
)

# ============================================================================
# Public API
# ============================================================================


def build_handoff_payload(
    args: SimpleNamespace,
    *,
    agent_id: str,
    task: Dict,
    lease: Dict,
    execution: Dict,
) -> Dict[str, object]:
    """Build one durable task handoff payload with a canonical transition capsule."""
    updated = now_ts()
    task_id = str(task.get('id') or '')
    task_branch = str(task.get('task_branch') or lease.get('task_branch') or '')
    lease_checkout = canonical_checkout_metadata(lease)
    last_step = str(getattr(args, 'last_step', '') or '').strip()
    next_action = str(getattr(args, 'next_action', '') or '').strip()
    blockers = _normalize_list(getattr(args, 'blocker', None))
    evidence_refs = _normalize_list(getattr(args, 'evidence_ref', None))
    spec_refs = _derived_spec_refs(args, task=task)
    recovery_commands = _normalize_list(getattr(args, 'recovery_command', None))
    owner_surface = _derived_owner_surface(args, task=task)
    proof_closure = _derived_proof_closure(args, task=task)
    integration_destination = (
        str(getattr(args, 'integration_destination', '') or '').strip()
        or lease_checkout['primary_expected_branch']
        or 'dev'
    )
    projection_policy = (
        str(getattr(args, 'projection_policy', '') or '').strip() or 'source-before-projection'
    )
    rollback_boundary = str(
        getattr(args, 'rollback_boundary', '') or ''
    ).strip() or _default_rollback_boundary(task_branch, lease_checkout=lease_checkout)
    file_manifest = _derived_file_manifest(args, task=task)
    if not recovery_commands and next_action:
        recovery_commands = [next_action]
    proof_commands = _normalize_list(getattr(args, 'proof_command', None)) or list(
        recovery_commands
    )
    closeout_commands = _normalize_list(getattr(args, 'closeout_command', None)) or (
        _default_closeout_commands(task_branch)
    )
    rollback_hint = str(getattr(args, 'rollback_hint', '') or '').strip() or (
        'Reconcile task state, then resume from the recorded next action.'
    )
    transition_capsule = build_transition_capsule(
        updated=updated,
        actor_id=agent_id,
        branch=lease_checkout['checkout_branch'] or task_branch,
        subject_kind='task',
        subject_id=task_id,
        status=str(task.get('status') or ''),
        task_branch=task_branch,
        execution_id=str(execution.get('execution_id') or ''),
        execution_disposition=str(execution.get('disposition') or ''),
        checkout_root=lease_checkout['checkout_root'],
        checkout_branch=lease_checkout['checkout_branch'],
        checkout_kind=lease_checkout['checkout_kind'],
        primary_root=lease_checkout['primary_root'],
        primary_expected_branch=lease_checkout['primary_expected_branch'],
        expected_checkout_root=lease_checkout.get('expected_checkout_root', ''),
        last_step=last_step,
        next_action=next_action,
        rollback_hint=rollback_hint,
        owner_surface=owner_surface,
        proof_closure=proof_closure,
        integration_destination=integration_destination,
        projection_policy=projection_policy,
        rollback_boundary=rollback_boundary,
        blockers=blockers,
        spec_refs=spec_refs,
        evidence_refs=evidence_refs,
        recovery_commands=recovery_commands,
        file_manifest=file_manifest,
        proof_commands=proof_commands,
        closeout_commands=closeout_commands,
    )
    transition_capsule = resolve_transition_capsule_closeout_contract(
        task=task,
        transition_capsule=transition_capsule,
    )
    transition_checkout = canonical_checkout_metadata(transition_capsule)
    return {
        'task_id': task_id,
        'title': str(task.get('title') or ''),
        'status': str(transition_capsule.get('status') or ''),
        'scope': str(task.get('scope') or ''),
        'task_branch': str(transition_capsule.get('task_branch') or ''),
        'execution_id': str(transition_capsule.get('execution_id') or ''),
        'execution_disposition': str(transition_capsule.get('execution_disposition') or ''),
        'agent_id': agent_id,
        'updated': str(transition_capsule.get('updated') or ''),
        **transition_checkout,
        'last_step': str(transition_capsule.get('last_step') or ''),
        'next_action': str(transition_capsule.get('next_action') or ''),
        'blockers': list(transition_capsule.get('blockers') or []),
        'evidence_refs': list(transition_capsule.get('evidence_refs') or []),
        'spec_refs': list(transition_capsule.get('spec_refs') or []),
        'recovery_commands': list(transition_capsule.get('recovery_commands') or []),
        'owner_surface': str(transition_capsule.get('owner_surface') or ''),
        'proof_closure': str(transition_capsule.get('proof_closure') or ''),
        'integration_destination': str(transition_capsule.get('integration_destination') or ''),
        'projection_policy': str(transition_capsule.get('projection_policy') or ''),
        'rollback_boundary': str(transition_capsule.get('rollback_boundary') or ''),
        'file_manifest': list(transition_capsule.get('file_manifest') or []),
        'proof_commands': list(transition_capsule.get('proof_commands') or []),
        'closeout_commands': list(transition_capsule.get('closeout_commands') or []),
        'rollback_hint': str(transition_capsule.get('rollback_hint') or ''),
        'transition_capsule': transition_capsule,
    }


def render_handoff_markdown(payload: Dict[str, object]) -> str:
    """Render one handoff payload into stable Markdown."""
    capsule = resolve_transition_capsule_snapshot(payload)
    blockers = list(capsule.get('blockers') or [])
    evidence_refs = list(capsule.get('evidence_refs') or [])
    spec_refs = list(capsule.get('spec_refs') or [])
    file_manifest = list(capsule.get('file_manifest') or [])
    recovery_commands = list(capsule.get('recovery_commands') or [])
    proof_commands = list(capsule.get('proof_commands') or [])
    closeout_commands = list(capsule.get('closeout_commands') or [])
    lines = [
        '# Task Handoff: {0}'.format(
            capsule.get('subject_id') or payload.get('task_id', 'unknown')
        ),
        '',
        '- **Updated**: {0}'.format(capsule.get('updated', '')),
        '- **Agent**: {0}'.format(capsule.get('actor_id') or payload.get('agent_id', '')),
        '- **Execution**: {0}'.format(capsule.get('execution_id', '')),
        '- **Execution Disposition**: {0}'.format(capsule.get('execution_disposition', '')),
        '- **Task Branch**: {0}'.format(capsule.get('task_branch', '')),
        '- **Checkout**: {0}'.format(capsule.get('checkout_root', '')),
        '- **Checkout Branch**: {0}'.format(capsule.get('checkout_branch', '')),
        '- **Primary Root**: {0}'.format(capsule.get('primary_root', '')),
        '- **Primary Branch**: {0}'.format(capsule.get('primary_expected_branch', '')),
        '- **Status**: {0}'.format(capsule.get('status', '')),
        '',
        '---',
        '',
        '## Last Completed Step',
        '',
        str(capsule.get('last_step') or ''),
        '',
        '---',
        '',
        '## Next Action',
        '',
        str(capsule.get('next_action') or ''),
        '',
        '---',
        '',
        '## Closeout Contract',
        '',
        '- **Owner Surface**: {0}'.format(capsule.get('owner_surface') or ''),
        '- **Proof Closure**: {0}'.format(capsule.get('proof_closure') or ''),
        '- **Integration Destination**: {0}'.format(capsule.get('integration_destination') or ''),
        '- **Projection Policy**: {0}'.format(capsule.get('projection_policy') or ''),
        '- **Rollback Boundary**: {0}'.format(capsule.get('rollback_boundary') or ''),
        '',
        '---',
        '',
        '## File Manifest',
        '',
    ]
    _append_markdown_list(lines, file_manifest)
    lines.extend(
        [
            '',
            '---',
            '',
            '## Blockers',
            '',
        ]
    )
    _append_markdown_list(lines, blockers)
    lines.extend(
        [
            '',
            '---',
            '',
            '## Evidence References',
            '',
        ]
    )
    _append_markdown_list(lines, evidence_refs)
    lines.extend(
        [
            '',
            '---',
            '',
            '## Spec References',
            '',
        ]
    )
    _append_markdown_list(lines, spec_refs)
    lines.extend(
        [
            '',
            '---',
            '',
            '## Recovery Commands',
            '',
        ]
    )
    _append_markdown_list(lines, recovery_commands, fenced=True)
    lines.extend(
        [
            '',
            '---',
            '',
            '## Proof Commands',
            '',
        ]
    )
    _append_markdown_list(lines, proof_commands, fenced=True)
    lines.extend(
        [
            '',
            '---',
            '',
            '## Closeout Commands',
            '',
        ]
    )
    _append_markdown_list(lines, closeout_commands, fenced=True)
    lines.extend(
        [
            '',
            '---',
            '',
            '## Rollback Hint',
            '',
            str(capsule.get('rollback_hint') or ''),
            '',
        ]
    )
    return '\n'.join(lines)


def handoff_closeout_error(*, task_id: str, payload: Dict[str, object]) -> str:
    """Return one user-facing closeout readiness error for a handoff payload."""
    gap_fields = transition_capsule_closeout_gaps(payload)
    if not gap_fields:
        return ''
    return 'Task handoff for {0} is not closeout-ready: missing {1}. {2}'.format(
        task_id,
        ', '.join(gap_fields),
        _HANDOFF_CLOSEOUT_DETAIL,
    )


def handoff_contract_field_mismatch(
    *,
    task_id: str,
    actual_source: Dict[str, object],
    expected_source: Dict[str, object],
    field: str,
    detail_prefix: str,
) -> str:
    """Return one convergence mismatch for a closeout-contract field."""
    actual = _normalized_contract_value(actual_source.get(field), field=field)
    expected = _normalized_contract_value(expected_source.get(field), field=field)
    if actual == expected:
        return ''
    return 'Handoff convergence failed for {0}: {1} {2} mismatch.'.format(
        task_id,
        detail_prefix,
        field,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_list(value: object) -> List[str]:
    if value is None:
        return []
    raw_items = [str(item) for item in value] if isinstance(value, (list, tuple)) else [str(value)]
    items: List[str] = []
    for raw in raw_items:
        token = raw.strip()
        if token and token not in items:
            items.append(token)
    return items


def _append_markdown_list(lines: List[str], items: List[str], *, fenced: bool = False) -> None:
    if not items:
        lines.append('- None')
        return
    prefix = '- `{0}`' if fenced else '- {0}'
    lines.extend([prefix.format(item) for item in items])


def _normalized_contract_value(value: object, *, field: str) -> object:
    if field in TRANSITION_CAPSULE_LIST_FIELDS:
        return tuple(_normalize_list(value))
    return str(value or '').strip()


def _derived_owner_surface(args: SimpleNamespace, *, task: Dict) -> str:
    return str(getattr(args, 'owner_surface', '') or '').strip() or _single_transition_token(
        task, field='owner_surfaces'
    )


def _derived_proof_closure(args: SimpleNamespace, *, task: Dict) -> str:
    return str(getattr(args, 'proof_closure', '') or '').strip() or _single_transition_token(
        task, field='proof_set_ids'
    )


def _derived_spec_refs(args: SimpleNamespace, *, task: Dict) -> List[str]:
    return _normalize_list(getattr(args, 'spec_ref', None)) or _normalize_list(
        task.get('context_refs')
    )


def _derived_file_manifest(args: SimpleNamespace, *, task: Dict) -> List[str]:
    explicit_manifest = _normalize_list(getattr(args, 'file_manifest', None))
    if explicit_manifest:
        return explicit_manifest
    return _merge_unique_tokens(task.get('files'), task.get('shared_files'))


def _single_transition_token(task: Dict, *, field: str) -> str:
    tokens = _transition_tokens(task, field=field)
    return tokens[0] if len(tokens) == 1 else ''


def _transition_tokens(task: Dict, *, field: str) -> List[str]:
    rows = task.get('transitions')
    if not isinstance(rows, list):
        return []
    tokens: List[str] = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        for token in _normalize_list(row.get(field)):
            if token in seen:
                continue
            seen.add(token)
            tokens.append(token)
    return tokens


def _default_rollback_boundary(task_branch: str, *, lease_checkout: Dict[str, str]) -> str:
    branch = str(task_branch or lease_checkout.get('checkout_branch') or '').strip()
    return 'branch:{0}'.format(branch) if branch else ''


def _default_closeout_commands(task_branch: str) -> List[str]:
    branch = str(task_branch or '').strip()
    if not branch:
        return []
    return ['di-effect repo task-branch closeout {0} [--delete]'.format(branch)]


def _merge_unique_tokens(*groups: object) -> List[str]:
    merged: List[str] = []
    seen = set()
    for group in groups:
        for token in _normalize_list(group):
            if token in seen:
                continue
            seen.add(token)
            merged.append(token)
    return merged
