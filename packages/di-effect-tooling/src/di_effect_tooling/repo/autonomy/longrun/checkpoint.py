"""Autonomy long-run checkpoint payloads.

Responsibility: build compact, resumable long-run checkpoint records for agentic execution.
Usage: import from the long-run CLI and focused tests.
Boundary: pure payload construction; filesystem writes live in the CLI module.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from typing import cast

from di_effect_stdlib.runtime.time import utc_now_iso
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

LONGRUN_CHECKPOINT_SCHEMA_VERSION = 'di-effect.autonomy-longrun-checkpoint.v1'
LONGRUN_EVENT_SCHEMA_VERSION = 'di-effect.autonomy-longrun-event.v1'
LONGRUN_STATUS_SCHEMA_VERSION = 'di-effect.autonomy-longrun-status.v1'
LONGRUN_NEXT_ACTION_SCHEMA_VERSION = 'di-effect.autonomy-longrun-next-action.v1'
LONGRUN_CAPSULE_SCHEMA_VERSION = 'di-effect.autonomy-longrun-capsule.v1'
LONGRUN_PHASE_STATUSES = ('pending', 'in_progress', 'completed', 'blocked', 'skipped')
_TERMINAL_PHASE_STATUSES = frozenset({'completed', 'skipped'})
_TITLE_PART_INDEX = 1
_STATUS_PART_INDEX = 2
_NEXT_ACTION_PART_INDEX = 3
_DEFAULT_ROLE = 'executor'

# ============================================================================
# Public API
# ============================================================================


def build_longrun_checkpoint(  # noqa: PLR0913
    *,
    goal: str,
    profile: str = 'pycharm-ai-chat',
    role: str = '',
    owner_surface: str = '',
    phase_specs: Sequence[str] = (),
    completed_phase_ids: Sequence[str] = (),
    active_phase_id: str = '',
    evidence_refs: Sequence[str] = (),
    workcell_refs: Sequence[str] = (),
    required_evidence_refs: Sequence[str] = (),
    touched_paths: Sequence[str] = (),
    allowed_paths: Sequence[str] = (),
    validation_commands: Sequence[str] = (),
    proof_commands: Sequence[str] = (),
    closeout_commands: Sequence[str] = (),
    blockers: Sequence[str] = (),
    assumptions: Sequence[str] = (),
    rollback_notes: Sequence[str] = (),
    branch_ref: str = '',
    commit_ref: str = '',
    worktree_ref: str = '',
    next_action: str = '',
    allow_autocontinue: bool = True,
    generated_at: str = '',
) -> Mapping[str, object]:
    """Build one compact long-run checkpoint payload."""
    resolved_generated_at = generated_at or utc_now_iso()
    phases = _normalize_phases(phase_specs)
    completed = _normalized_token_set(completed_phase_ids)
    phases = [_apply_completion(row, completed) for row in phases]
    active = _select_active_phase(phases, active_phase_id)
    phases = _mark_active_phase(phases, active)
    active_id = str(active.get('id') or '')
    active = _select_active_phase(phases, active_id)
    completed_count = _completed_phase_count(phases)
    phase_count = len(phases)
    status = _checkpoint_status(phases, active)
    normalized_profile = _normalize_token(profile, default='pycharm-ai-chat')
    normalized_role = _normalize_token(role, default=_DEFAULT_ROLE)
    normalized_goal = str(goal or '').strip() or 'continue governed repository progress'
    checkpoint_id = _checkpoint_id(normalized_profile, resolved_generated_at)
    evidence = _unique_strings(evidence_refs)
    required_evidence = _unique_strings(required_evidence_refs)
    blocker_rows = _unique_strings(blockers)
    evidence_gate = _evidence_gate_payload(
        required_evidence_refs=required_evidence,
        evidence_refs=evidence,
        blockers=blocker_rows,
    )
    action = _next_action_payload(
        phases=phases,
        active=active,
        next_action=next_action,
        allow_autocontinue=allow_autocontinue,
        blockers=blocker_rows,
        evidence_gate=evidence_gate,
    )
    return {
        'schema_version': LONGRUN_CHECKPOINT_SCHEMA_VERSION,
        'checkpoint_id': checkpoint_id,
        'status': status,
        'profile': normalized_profile,
        'role': normalized_role,
        'owner_surface': str(owner_surface or '').strip(),
        'goal': normalized_goal,
        'generated_at': resolved_generated_at,
        'command': build_command_plane_tool_text('repo.autonomy.longrun'),
        'active_phase_id': active.get('id') or '',
        'completed_phase_count': completed_count,
        'phase_count': phase_count,
        'phases': phases,
        'evidence_refs': evidence,
        'transition_workcell_refs': _unique_strings(workcell_refs),
        'required_evidence_refs': required_evidence,
        'evidence_gate': evidence_gate,
        'touched_paths': _unique_strings(touched_paths),
        'allowed_paths': _unique_strings(allowed_paths),
        'validation_commands': _unique_strings(validation_commands),
        'proof_commands': _unique_strings(proof_commands),
        'closeout_commands': _unique_strings(closeout_commands),
        'blockers': blocker_rows,
        'assumptions': _unique_strings(assumptions),
        'rollback_notes': _unique_strings(rollback_notes),
        'branch_ref': str(branch_ref or '').strip(),
        'commit_ref': str(commit_ref or '').strip(),
        'worktree_ref': str(worktree_ref or '').strip(),
        'next_action': action,
        'resume_command': build_command_plane_tool_text(
            'repo.autonomy.longrun',
            '--profile',
            normalized_profile,
        ),
        'policy': {
            'allow_autocontinue': bool(allow_autocontinue),
            'writes_checkpoint': True,
            'writes_event': True,
            'executes_processes': False,
            'executes_proofs': False,
            'executes_providers': False,
            'persists_provider_state': False,
            'mutates_repository': False,
            'performs_rollback': False,
        },
    }


def build_longrun_event(payload: Mapping[str, object]) -> Mapping[str, object]:
    """Build a compact JSONL event row from a checkpoint payload."""
    next_action = _mapping(payload.get('next_action'))
    evidence_gate = _mapping(payload.get('evidence_gate'))
    return {
        'schema_version': LONGRUN_EVENT_SCHEMA_VERSION,
        'event': 'autonomy.longrun.checkpoint',
        'checkpoint_id': payload.get('checkpoint_id') or '',
        'status': payload.get('status') or 'unknown',
        'profile': payload.get('profile') or '',
        'role': payload.get('role') or '',
        'goal': payload.get('goal') or '',
        'generated_at': payload.get('generated_at') or '',
        'active_phase_id': payload.get('active_phase_id') or '',
        'completed_phase_count': payload.get('completed_phase_count') or 0,
        'phase_count': payload.get('phase_count') or 0,
        'next_action_summary': next_action.get('summary') or '',
        'evidence_gate_status': evidence_gate.get('status') or 'unknown',
        'blocker_count': len(_sequence(payload.get('blockers'))),
        'evidence_refs': list(_sequence(payload.get('evidence_refs'))),
        'transition_workcell_refs': list(_sequence(payload.get('transition_workcell_refs'))),
    }


def longrun_checkpoint_summary_lines(payload: Mapping[str, object]) -> tuple[str, ...]:
    """Return compact human-readable checkpoint summary lines."""
    next_action = _mapping(payload.get('next_action'))
    evidence_gate = _mapping(payload.get('evidence_gate'))
    return (
        'schema: {}'.format(payload.get('schema_version') or LONGRUN_CHECKPOINT_SCHEMA_VERSION),
        'status: {}'.format(payload.get('status') or 'unknown'),
        'profile: {}'.format(payload.get('profile') or '-'),
        'role: {}'.format(payload.get('role') or _DEFAULT_ROLE),
        'goal: {}'.format(payload.get('goal') or '-'),
        'progress: {}/{}'.format(
            payload.get('completed_phase_count') or 0,
            payload.get('phase_count') or 0,
        ),
        'active_phase: {}'.format(payload.get('active_phase_id') or '-'),
        'evidence_gate: {}'.format(evidence_gate.get('status') or 'unknown'),
        'blockers: {}'.format(len(_sequence(payload.get('blockers')))),
        'next_action: {}'.format(next_action.get('summary') or '-'),
        'resume: {}'.format(payload.get('resume_command') or '-'),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_phases(phase_specs: Sequence[str]) -> list[dict[str, object]]:
    rows = [_parse_phase_spec(spec) for spec in phase_specs if str(spec or '').strip()]
    if not rows:
        rows = [
            {
                'id': 'execution',
                'title': 'Current long-run batch',
                'status': 'in_progress',
                'next_action': 'continue the current bounded implementation batch',
                'evidence_refs': [],
            }
        ]
    return _dedupe_phase_rows(rows)


def _parse_phase_spec(spec: str) -> dict[str, object]:
    parts = str(spec or '').split(':', 3)
    phase_id = _normalize_token(parts[0] if parts else '', default='phase')
    title = (
        str(parts[_TITLE_PART_INDEX] if len(parts) > _TITLE_PART_INDEX else phase_id).strip()
        or phase_id
    )
    status = _normalize_phase_status(
        parts[_STATUS_PART_INDEX] if len(parts) > _STATUS_PART_INDEX else ''
    )
    next_action = str(
        parts[_NEXT_ACTION_PART_INDEX] if len(parts) > _NEXT_ACTION_PART_INDEX else ''
    ).strip()
    return {
        'id': phase_id,
        'title': title,
        'status': status,
        'next_action': next_action,
        'evidence_refs': [],
    }


def _dedupe_phase_rows(rows: Iterable[Mapping[str, object]]) -> list[dict[str, object]]:
    result: list[dict[str, object]] = []
    seen: set[str] = set()
    for row in rows:
        phase_id = _normalize_token(row.get('id'), default='phase')
        if phase_id in seen:
            continue
        seen.add(phase_id)
        result.append(
            {
                'id': phase_id,
                'title': str(row.get('title') or phase_id).strip() or phase_id,
                'status': _normalize_phase_status(row.get('status')),
                'next_action': str(row.get('next_action') or '').strip(),
                'evidence_refs': list(_sequence(row.get('evidence_refs'))),
            }
        )
    return result


def _apply_completion(
    row: Mapping[str, object],
    completed_phase_ids: Sequence[str],
) -> dict[str, object]:
    phase = dict(row)
    if phase.get('id') in completed_phase_ids:
        phase['status'] = 'completed'
    return phase


def _select_active_phase(
    phases: Sequence[Mapping[str, object]],
    active_phase_id: str,
) -> Mapping[str, object]:
    requested = _normalize_token(active_phase_id, default='')
    if requested:
        for row in phases:
            if row.get('id') == requested:
                return row
    for row in phases:
        if row.get('status') == 'in_progress':
            return row
    for row in phases:
        if row.get('status') not in _TERMINAL_PHASE_STATUSES:
            return row
    return {}


def _mark_active_phase(
    phases: Sequence[Mapping[str, object]],
    active: Mapping[str, object],
) -> list[dict[str, object]]:
    active_id = active.get('id') if active else ''
    if not active_id:
        return [dict(row) for row in phases]
    rows = []
    for row in phases:
        next_row = dict(row)
        if next_row.get('id') == active_id and next_row.get('status') == 'pending':
            next_row['status'] = 'in_progress'
        rows.append(next_row)
    return rows


def _checkpoint_status(
    phases: Sequence[Mapping[str, object]],
    active: Mapping[str, object],
) -> str:
    if any(row.get('status') == 'blocked' for row in phases):
        return 'blocked'
    if phases and _completed_phase_count(phases) == len(phases):
        return 'completed'
    if active:
        return 'running'
    return 'planned'


def _completed_phase_count(phases: Sequence[Mapping[str, object]]) -> int:
    return len([row for row in phases if row.get('status') in _TERMINAL_PHASE_STATUSES])


def _next_action_payload(
    *,
    phases: Sequence[Mapping[str, object]],
    active: Mapping[str, object],
    next_action: str,
    allow_autocontinue: bool,
    blockers: Sequence[str],
    evidence_gate: Mapping[str, object],
) -> Mapping[str, object]:
    explicit = str(next_action or '').strip()
    if explicit:
        summary = explicit
    elif blockers:
        summary = f'resolve blocker before continuing: {blockers[0]}'
    elif evidence_gate.get('status') == 'missing':
        missing = _sequence(evidence_gate.get('missing_refs'))
        summary = 'collect required evidence before continuing: {}'.format(
            ','.join(str(item) for item in missing) or 'required evidence'
        )
    elif active:
        summary = str(active.get('next_action') or '').strip()
        if not summary:
            summary = 'continue phase {}: {}'.format(
                active.get('id') or '-',
                active.get('title') or 'untitled',
            )
    elif phases:
        summary = 'all phases complete; run validation and close out the task branch'
    else:
        summary = 'create the first bounded phase and continue'
    gate_allows = evidence_gate.get('status') in ('not-required', 'satisfied')
    blocked = bool(blockers) or not gate_allows
    return {
        'kind': 'blocked' if blocked else ('continue' if active else 'closeout'),
        'phase_id': active.get('id') if active else '',
        'summary': summary,
        'requires_human': bool(blockers),
        'autocontinue_allowed': bool(allow_autocontinue and not blocked),
    }


def _evidence_gate_payload(
    *,
    required_evidence_refs: Sequence[str],
    evidence_refs: Sequence[str],
    blockers: Sequence[str],
) -> Mapping[str, object]:
    required = _unique_strings(required_evidence_refs)
    evidence = set(_unique_strings(evidence_refs))
    missing = [ref for ref in required if ref not in evidence]
    if blockers:
        status = 'blocked'
    elif missing:
        status = 'missing'
    elif required:
        status = 'satisfied'
    else:
        status = 'not-required'
    return {
        'status': status,
        'required_refs': required,
        'missing_refs': missing,
        'satisfied_refs': [ref for ref in required if ref in evidence],
    }


def _normalize_phase_status(value: object) -> str:
    token = _normalize_token(value, default='pending')
    aliases = {
        'active': 'in_progress',
        'in-progress': 'in_progress',
        'running': 'in_progress',
        'done': 'completed',
        'complete': 'completed',
    }
    token = aliases.get(token, token)
    if token in LONGRUN_PHASE_STATUSES:
        return token
    return 'pending'


def _checkpoint_id(profile: str, generated_at: str) -> str:
    stamp = _normalize_token(generated_at, default='latest')
    return f'longrun.{profile}.{stamp}'


def _normalized_token_set(values: Sequence[str]) -> tuple[str, ...]:
    return tuple(_unique_strings(_normalize_token(value, default='') for value in values))


def _normalize_token(value: object, *, default: str) -> str:
    token = str(value or '').strip().lower().replace(' ', '-').replace('_', '-')
    chars = []
    for char in token:
        if char.isalnum() or char in ('-', '.'):
            chars.append(char)
    normalized = ''.join(chars).strip('-')
    return normalized or default


def _unique_strings(values: Iterable[object]) -> list[str]:
    result = []
    seen = set()
    for value in values:
        text = str(value or '').strip()
        if not text or text in seen:
            continue
        seen.add(text)
        result.append(text)
    return result


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return value
    return ()
