"""Task handoff capsule helpers.

Responsibility: build, validate, and render task handoff capsule payloads.
Usage: import from task handoff command orchestration when persisting or verifying handoff artifacts.
Boundary: pure payload shaping only; file IO and control-plane mutation live in sibling commands.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_cli.control_plane.core.time import now_ts
from di_effect_cli.control_plane.state.analysis.closeout.contract import (
    resolve_transition_capsule_closeout_contract,
)
from di_effect_cli.control_plane.state.analysis.closeout.plan import closeout_plan_summary_lines
from di_effect_cli.control_plane.state.analysis.closeout.plan import closeout_plan_summary_text
from di_effect_cli.control_plane.state.analysis.closeout.plan import (
    resolve_transition_closeout_plan,
)
from di_effect_contracts.repo.transitions.capsule.build import build_transition_capsule
from di_effect_contracts.repo.transitions.capsule.fields import TRANSITION_CAPSULE_LIST_FIELDS
from di_effect_contracts.repo.transitions.capsule.normalization import (
    resolve_transition_capsule_snapshot,
)
from di_effect_core.normalize.projection.execution import project_mapping
from di_effect_core.normalize.projection.model import projection_field
from di_effect_core.normalize.projection.model import projection_fields
from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_core.normalize.tokens.sequences.text import collect_value_tokens
from di_effect_core.normalize.tokens.text import first_text_token
from di_effect_core.normalize.tokens.text import text_token
from di_effect_tooling.repo.control_plane.checkout import canonical_checkout_metadata
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Types and Constants
# ============================================================================

_HANDOFF_CLOSEOUT_DETAIL = (
    'Provide the missing handoff flags or tighten the task transitions/files so the closeout '
    'contract can be derived.'
)
_HANDOFF_TASK_FIELDS = (
    projection_field('task_id', source='id', normalizer=text_token, default=''),
    projection_field('title', normalizer=text_token, default=''),
    projection_field('scope', normalizer=text_token, default=''),
)
_HANDOFF_TRANSITION_TEXT_FIELDS = (
    *projection_fields(
        (
            'status',
            'task_branch',
            'execution_id',
            'execution_disposition',
            'updated',
            'last_step',
            'next_action',
            'owner_surface',
            'proof_closure',
            'integration_destination',
            'projection_policy',
            'rollback_boundary',
            'rollback_hint',
        ),
        normalizer=text_token,
        default='',
    ),
)
_HANDOFF_TRANSITION_LIST_FIELDS = projection_fields(
    (
        'blockers',
        'evidence_refs',
        'spec_refs',
        'recovery_commands',
        'file_manifest',
        'proof_commands',
        'closeout_commands',
    ),
    normalizer=list_tokens,
    default=[],
)

# ============================================================================
# Public API
# ============================================================================


def build_handoff_payload(
    args: RuntimeNamespace,
    *,
    agent_id: str,
    task: Dict,
    lease: Dict,
    execution: Dict,
) -> Dict[str, object]:
    """Build one durable task handoff payload with a canonical transition capsule."""
    updated = now_ts()
    task_id = text_token(task.get('id'))
    task_branch = first_text_token(task.get('task_branch'), lease.get('task_branch'))
    lease_checkout = canonical_checkout_metadata(lease)
    last_step = text_token(getattr(args, 'last_step', ''))
    next_action = text_token(getattr(args, 'next_action', ''))
    blockers = collect_value_tokens(getattr(args, 'blocker', None))
    evidence_refs = collect_value_tokens(getattr(args, 'evidence_ref', None))
    spec_refs = collect_value_tokens(getattr(args, 'spec_ref', None))
    recovery_commands = collect_value_tokens(getattr(args, 'recovery_command', None))
    owner_surface = text_token(getattr(args, 'owner_surface', ''))
    proof_closure = text_token(getattr(args, 'proof_closure', ''))
    integration_destination = text_token(getattr(args, 'integration_destination', ''))
    projection_policy = text_token(getattr(args, 'projection_policy', ''))
    rollback_boundary = text_token(getattr(args, 'rollback_boundary', ''))
    file_manifest = collect_value_tokens(getattr(args, 'file_manifest', None))
    proof_commands = collect_value_tokens(getattr(args, 'proof_command', None))
    closeout_commands = collect_value_tokens(getattr(args, 'closeout_command', None))
    rollback_hint = text_token(getattr(args, 'rollback_hint', '')) or (
        'Reconcile task state, then resume from the recorded next action.'
    )
    transition_capsule = build_transition_capsule(
        updated=updated,
        actor_id=agent_id,
        branch=first_text_token(lease_checkout.get('checkout_branch'), task_branch),
        subject_kind='task',
        subject_id=task_id,
        status=text_token(task.get('status')),
        task_branch=task_branch,
        execution_id=text_token(execution.get('execution_id')),
        execution_disposition=text_token(execution.get('disposition')),
        checkout_root=text_token(lease_checkout.get('checkout_root')),
        checkout_branch=text_token(lease_checkout.get('checkout_branch')),
        checkout_kind=text_token(lease_checkout.get('checkout_kind')),
        primary_root=text_token(lease_checkout.get('primary_root')),
        primary_expected_branch=text_token(lease_checkout.get('primary_expected_branch')),
        expected_checkout_root=text_token(lease_checkout.get('expected_checkout_root')),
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
    payload = project_mapping(task, _HANDOFF_TASK_FIELDS)
    payload.update(project_mapping(transition_capsule, _HANDOFF_TRANSITION_TEXT_FIELDS))
    payload.update(project_mapping(transition_capsule, _HANDOFF_TRANSITION_LIST_FIELDS))
    payload.update(transition_checkout)
    payload['agent_id'] = text_token(agent_id)
    payload['transition_capsule'] = transition_capsule
    return payload


def render_handoff_markdown(payload: Dict[str, object]) -> str:
    """Render one handoff payload into stable Markdown."""
    capsule = resolve_transition_capsule_snapshot(payload)
    closeout_plan = _handoff_closeout_plan(payload)
    blockers = list_tokens(capsule.get('blockers'))
    evidence_refs = list_tokens(capsule.get('evidence_refs'))
    spec_refs = list_tokens(capsule.get('spec_refs'))
    file_manifest = list_tokens(capsule.get('file_manifest'))
    recovery_commands = list_tokens(capsule.get('recovery_commands'))
    proof_commands = list_tokens(capsule.get('proof_commands'))
    closeout_commands = list_tokens(capsule.get('closeout_commands'))
    closeout_state = first_text_token(closeout_plan.get('label'), closeout_plan.get('state'))
    lines = [
        '# Task Handoff: {}'.format(capsule.get('subject_id') or payload.get('task_id', 'unknown')),
        '',
        '- **Updated**: {}'.format(capsule.get('updated', '')),
        '- **Agent**: {}'.format(capsule.get('actor_id') or payload.get('agent_id', '')),
        '- **Execution**: {}'.format(capsule.get('execution_id', '')),
        '- **Execution Disposition**: {}'.format(capsule.get('execution_disposition', '')),
        '- **Task Branch**: {}'.format(capsule.get('task_branch', '')),
        '- **Checkout**: {}'.format(capsule.get('checkout_root', '')),
        '- **Checkout Branch**: {}'.format(capsule.get('checkout_branch', '')),
        '- **Primary Root**: {}'.format(capsule.get('primary_root', '')),
        '- **Primary Branch**: {}'.format(capsule.get('primary_expected_branch', '')),
        '- **Status**: {}'.format(capsule.get('status', '')),
        '',
        '---',
        '',
        '## Last Completed Step',
        '',
        str(capsule.get('last_step') or ''),
        '',
        '---',
        '',
        '## Closeout Plan',
        '',
        '- **State**: {}'.format(closeout_state or 'unknown'),
        '- **Owner Surface**: {}'.format(closeout_plan.get('owner_surface') or ''),
        '- **Proof Closure**: {}'.format(closeout_plan.get('proof_closure') or ''),
        '- **Integration Destination**: {}'.format(
            closeout_plan.get('integration_destination') or ''
        ),
        '- **Projection Policy**: {}'.format(closeout_plan.get('projection_policy') or ''),
        '- **Rollback Boundary**: {}'.format(closeout_plan.get('rollback_boundary') or ''),
        '',
    ]
    _append_markdown_list(lines, closeout_plan_summary_lines(closeout_plan))
    lines.extend(
        [
            '',
            '---',
            '',
            '## File Manifest',
            '',
        ]
    )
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
    closeout_plan = _handoff_closeout_plan(payload, task_id=task_id)
    gap_fields = list_tokens(closeout_plan.get('closeout_gap_fields'))
    if not gap_fields:
        return ''
    return f'Task handoff for {task_id} is not closeout-ready. {closeout_plan_summary_text(closeout_plan)} {_HANDOFF_CLOSEOUT_DETAIL}'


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
    return f'Handoff convergence failed for {task_id}: {detail_prefix} {field} mismatch.'


# ============================================================================
# Private Helpers
# ============================================================================


def _append_markdown_list(lines: List[str], items: List[str], *, fenced: bool = False) -> None:
    if not items:
        lines.append('- None')
        return
    prefix = '- `{0}`' if fenced else '- {0}'
    lines.extend([prefix.format(item) for item in items])


def _normalized_contract_value(value: object, *, field: str) -> object:
    if field in TRANSITION_CAPSULE_LIST_FIELDS:
        return tuple(collect_value_tokens(value))
    return text_token(value)


def _handoff_closeout_plan(
    payload: Dict[str, object],
    *,
    task_id: str = '',
) -> Dict[str, object]:
    capsule = resolve_transition_capsule_snapshot(payload)
    resolved_task_id = first_text_token(task_id, capsule.get('subject_id'), payload.get('task_id'))
    return resolve_transition_closeout_plan(
        capsule,
        task_id=resolved_task_id,
        handoff_ready=True,
    )
