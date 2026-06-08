"""Autonomy long-run bounded view payloads.

Responsibility: project checkpoint records into status, next-action, and context capsule views.
Usage: import from the long-run CLI and focused tests.
Boundary: pure payload projection; checkpoint construction stays in the checkpoint module.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from typing import cast

from di_effect_tooling.repo.autonomy.longrun.checkpoint import LONGRUN_CAPSULE_SCHEMA_VERSION
from di_effect_tooling.repo.autonomy.longrun.checkpoint import LONGRUN_NEXT_ACTION_SCHEMA_VERSION
from di_effect_tooling.repo.autonomy.longrun.checkpoint import LONGRUN_STATUS_SCHEMA_VERSION

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_ROLE = 'executor'

# ============================================================================
# Public API
# ============================================================================


def longrun_status_payload(payload: Mapping[str, object]) -> Mapping[str, object]:
    """Return one bounded status payload for a long-run checkpoint."""
    evidence_gate = _mapping(payload.get('evidence_gate'))
    return {
        'schema_version': LONGRUN_STATUS_SCHEMA_VERSION,
        'checkpoint_id': payload.get('checkpoint_id') or '',
        'status': payload.get('status') or 'unknown',
        'profile': payload.get('profile') or '',
        'role': payload.get('role') or _DEFAULT_ROLE,
        'goal': payload.get('goal') or '',
        'generated_at': payload.get('generated_at') or '',
        'active_phase_id': payload.get('active_phase_id') or '',
        'completed_phase_count': payload.get('completed_phase_count') or 0,
        'phase_count': payload.get('phase_count') or 0,
        'evidence_gate_status': evidence_gate.get('status') or 'unknown',
        'blocker_count': len(_sequence(payload.get('blockers'))),
        'evidence_ref_count': len(_sequence(payload.get('evidence_refs'))),
        'workcell_ref_count': len(_sequence(payload.get('transition_workcell_refs'))),
        'branch_ref': payload.get('branch_ref') or '',
        'commit_ref': payload.get('commit_ref') or '',
        'worktree_ref': payload.get('worktree_ref') or '',
    }


def longrun_next_action_card(payload: Mapping[str, object]) -> Mapping[str, object]:
    """Return one low-token next-action card from a checkpoint payload."""
    next_action = _mapping(payload.get('next_action'))
    evidence_gate = _mapping(payload.get('evidence_gate'))
    return {
        'schema_version': LONGRUN_NEXT_ACTION_SCHEMA_VERSION,
        'checkpoint_id': payload.get('checkpoint_id') or '',
        'status': payload.get('status') or 'unknown',
        'goal': payload.get('goal') or '',
        'role': payload.get('role') or _DEFAULT_ROLE,
        'owner_surface': payload.get('owner_surface') or '',
        'active_phase_id': payload.get('active_phase_id') or '',
        'kind': next_action.get('kind') or 'continue',
        'summary': next_action.get('summary') or '',
        'requires_human': bool(next_action.get('requires_human')),
        'autocontinue_allowed': bool(next_action.get('autocontinue_allowed')),
        'evidence_gate_status': evidence_gate.get('status') or 'unknown',
        'missing_evidence_refs': list(_sequence(evidence_gate.get('missing_refs'))),
        'blockers': list(_sequence(payload.get('blockers'))),
        'assumptions': list(_sequence(payload.get('assumptions'))),
        'allowed_paths': list(_sequence(payload.get('allowed_paths'))),
        'validation_commands': list(_sequence(payload.get('validation_commands'))),
        'proof_commands': list(_sequence(payload.get('proof_commands'))),
        'closeout_commands': list(_sequence(payload.get('closeout_commands'))),
        'evidence_refs': list(_sequence(payload.get('evidence_refs'))),
        'transition_workcell_refs': list(_sequence(payload.get('transition_workcell_refs'))),
        'resume_command': payload.get('resume_command') or '',
    }


def longrun_context_capsule(payload: Mapping[str, object]) -> Mapping[str, object]:
    """Return one bounded agent-facing context capsule for a long-run checkpoint."""
    status = longrun_status_payload(payload)
    next_action = longrun_next_action_card(payload)
    return {
        'schema_version': LONGRUN_CAPSULE_SCHEMA_VERSION,
        'scope': 'agentic-longrun-context-capsule',
        'checkpoint': status,
        'goal': payload.get('goal') or '',
        'profile': payload.get('profile') or '',
        'role': payload.get('role') or _DEFAULT_ROLE,
        'owner_surface': payload.get('owner_surface') or '',
        'phase': {
            'active_phase_id': payload.get('active_phase_id') or '',
            'completed_phase_count': payload.get('completed_phase_count') or 0,
            'phase_count': payload.get('phase_count') or 0,
            'rows': list(_sequence(payload.get('phases'))),
        },
        'next_action': next_action,
        'work': {
            'allowed_paths': list(_sequence(payload.get('allowed_paths'))),
            'touched_paths': list(_sequence(payload.get('touched_paths'))),
            'branch_ref': payload.get('branch_ref') or '',
            'commit_ref': payload.get('commit_ref') or '',
            'worktree_ref': payload.get('worktree_ref') or '',
        },
        'proof': {
            'proof_commands': list(_sequence(payload.get('proof_commands'))),
            'validation_commands': list(_sequence(payload.get('validation_commands'))),
            'required_evidence_refs': list(_sequence(payload.get('required_evidence_refs'))),
            'evidence_refs': list(_sequence(payload.get('evidence_refs'))),
            'evidence_gate': _mapping(payload.get('evidence_gate')),
        },
        'closeout': {
            'closeout_commands': list(_sequence(payload.get('closeout_commands'))),
            'rollback_notes': list(_sequence(payload.get('rollback_notes'))),
        },
        'coordination': {
            'blockers': list(_sequence(payload.get('blockers'))),
            'assumptions': list(_sequence(payload.get('assumptions'))),
            'transition_workcell_refs': list(_sequence(payload.get('transition_workcell_refs'))),
        },
        'policy': dict(_mapping(payload.get('policy'))),
        'deep_context_refs': _deep_context_refs(payload),
    }


def longrun_status_summary_lines(payload: Mapping[str, object]) -> tuple[str, ...]:
    """Return compact human-readable status lines."""
    status = longrun_status_payload(payload)
    return (
        'schema: {}'.format(status.get('schema_version') or LONGRUN_STATUS_SCHEMA_VERSION),
        'status: {}'.format(status.get('status') or 'unknown'),
        'profile: {}'.format(status.get('profile') or '-'),
        'role: {}'.format(status.get('role') or _DEFAULT_ROLE),
        'progress: {}/{}'.format(
            status.get('completed_phase_count') or 0,
            status.get('phase_count') or 0,
        ),
        'active_phase: {}'.format(status.get('active_phase_id') or '-'),
        'evidence_gate: {}'.format(status.get('evidence_gate_status') or 'unknown'),
        'blockers: {}'.format(status.get('blocker_count') or 0),
        'checkpoint: {}'.format(status.get('checkpoint_id') or '-'),
    )


def longrun_next_action_summary_lines(payload: Mapping[str, object]) -> tuple[str, ...]:
    """Return compact human-readable next-action card lines."""
    card = longrun_next_action_card(payload)
    return (
        'schema: {}'.format(card.get('schema_version') or LONGRUN_NEXT_ACTION_SCHEMA_VERSION),
        'goal: {}'.format(card.get('goal') or '-'),
        'role: {}'.format(card.get('role') or _DEFAULT_ROLE),
        'active_phase: {}'.format(card.get('active_phase_id') or '-'),
        'next_action: {}'.format(card.get('summary') or '-'),
        'autocontinue: {}'.format(str(bool(card.get('autocontinue_allowed'))).lower()),
        'requires_human: {}'.format(str(bool(card.get('requires_human'))).lower()),
        'evidence_gate: {}'.format(card.get('evidence_gate_status') or 'unknown'),
        'blockers: {}'.format(len(_sequence(card.get('blockers')))),
        'resume: {}'.format(card.get('resume_command') or '-'),
    )


def longrun_capsule_summary_lines(payload: Mapping[str, object]) -> tuple[str, ...]:
    """Return compact human-readable capsule lines."""
    capsule = longrun_context_capsule(payload)
    checkpoint = _mapping(capsule.get('checkpoint'))
    next_action = _mapping(capsule.get('next_action'))
    proof = _mapping(capsule.get('proof'))
    work = _mapping(capsule.get('work'))
    return (
        'schema: {}'.format(capsule.get('schema_version') or LONGRUN_CAPSULE_SCHEMA_VERSION),
        'scope: {}'.format(capsule.get('scope') or 'agentic-longrun-context-capsule'),
        'status: {}'.format(checkpoint.get('status') or 'unknown'),
        'role: {}'.format(capsule.get('role') or _DEFAULT_ROLE),
        'owner_surface: {}'.format(capsule.get('owner_surface') or '-'),
        'active_phase: {}'.format(_mapping(capsule.get('phase')).get('active_phase_id') or '-'),
        'next_action: {}'.format(next_action.get('summary') or '-'),
        'evidence_gate: {}'.format(_mapping(proof.get('evidence_gate')).get('status') or 'unknown'),
        'proof_commands: {}'.format(_summary_tokens(proof.get('proof_commands'))),
        'validation_commands: {}'.format(_summary_tokens(proof.get('validation_commands'))),
        'allowed_paths: {}'.format(_summary_tokens(work.get('allowed_paths'))),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _deep_context_refs(payload: Mapping[str, object]) -> Mapping[str, object]:
    return {
        'checkpoint_id': payload.get('checkpoint_id') or '',
        'evidence_refs': list(_sequence(payload.get('evidence_refs'))),
        'transition_workcell_refs': list(_sequence(payload.get('transition_workcell_refs'))),
        'worktree_ref': payload.get('worktree_ref') or '',
        'branch_ref': payload.get('branch_ref') or '',
        'commit_ref': payload.get('commit_ref') or '',
    }


def _summary_tokens(value: object) -> str:
    tokens = [str(item) for item in _sequence(value) if str(item or '').strip()]
    if not tokens:
        return '-'
    return ','.join(tokens)


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast('Mapping[str, object]', value)
    return {}


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return value
    return ()
