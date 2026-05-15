"""Autonomy long-run checkpoint payloads.

Responsibility: build compact, resumable long-run checkpoint records for agentic execution.
Usage: import from the long-run CLI and focused tests.
Boundary: pure payload construction; filesystem writes live in the CLI module.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.runtime.time import utc_now_iso
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

LONGRUN_CHECKPOINT_SCHEMA_VERSION = 'di-effect.autonomy-longrun-checkpoint.v1'
LONGRUN_EVENT_SCHEMA_VERSION = 'di-effect.autonomy-longrun-event.v1'

LONGRUN_PHASE_STATUSES = ('pending', 'in_progress', 'completed', 'blocked', 'skipped')
_TERMINAL_PHASE_STATUSES = frozenset({'completed', 'skipped'})
_TITLE_PART_INDEX = 1
_STATUS_PART_INDEX = 2
_NEXT_ACTION_PART_INDEX = 3

# ============================================================================
# Public API
# ============================================================================


def build_longrun_checkpoint(
    *,
    goal: str,
    profile: str = 'pycharm-ai-chat',
    phase_specs: Sequence[str] = (),
    completed_phase_ids: Sequence[str] = (),
    active_phase_id: str = '',
    evidence_refs: Sequence[str] = (),
    workcell_refs: Sequence[str] = (),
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
    active = _select_active_phase(phases, active.get('id') or '')
    completed_count = _completed_phase_count(phases)
    phase_count = len(phases)
    status = _checkpoint_status(phases, active)
    normalized_profile = _normalize_token(profile, default='pycharm-ai-chat')
    normalized_goal = str(goal or '').strip() or 'continue governed repository progress'
    checkpoint_id = _checkpoint_id(normalized_profile, resolved_generated_at)
    action = _next_action_payload(
        phases=phases,
        active=active,
        next_action=next_action,
        allow_autocontinue=allow_autocontinue,
    )
    return {
        'schema_version': LONGRUN_CHECKPOINT_SCHEMA_VERSION,
        'checkpoint_id': checkpoint_id,
        'status': status,
        'profile': normalized_profile,
        'goal': normalized_goal,
        'generated_at': resolved_generated_at,
        'command': build_command_plane_tool_text('repo.autonomy.longrun'),
        'active_phase_id': active.get('id') or '',
        'completed_phase_count': completed_count,
        'phase_count': phase_count,
        'phases': phases,
        'evidence_refs': _unique_strings(evidence_refs),
        'transition_workcell_refs': _unique_strings(workcell_refs),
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
    return {
        'schema_version': LONGRUN_EVENT_SCHEMA_VERSION,
        'event': 'autonomy.longrun.checkpoint',
        'checkpoint_id': payload.get('checkpoint_id') or '',
        'status': payload.get('status') or 'unknown',
        'profile': payload.get('profile') or '',
        'goal': payload.get('goal') or '',
        'generated_at': payload.get('generated_at') or '',
        'active_phase_id': payload.get('active_phase_id') or '',
        'completed_phase_count': payload.get('completed_phase_count') or 0,
        'phase_count': payload.get('phase_count') or 0,
        'next_action_summary': next_action.get('summary') or '',
        'evidence_refs': list(_sequence(payload.get('evidence_refs'))),
        'transition_workcell_refs': list(_sequence(payload.get('transition_workcell_refs'))),
    }


def longrun_checkpoint_summary_lines(payload: Mapping[str, object]) -> Tuple[str, ...]:
    """Return compact human-readable checkpoint summary lines."""
    next_action = _mapping(payload.get('next_action'))
    return (
        'schema: {}'.format(payload.get('schema_version') or LONGRUN_CHECKPOINT_SCHEMA_VERSION),
        'status: {}'.format(payload.get('status') or 'unknown'),
        'profile: {}'.format(payload.get('profile') or '-'),
        'goal: {}'.format(payload.get('goal') or '-'),
        'progress: {}/{}'.format(
            payload.get('completed_phase_count') or 0,
            payload.get('phase_count') or 0,
        ),
        'active_phase: {}'.format(payload.get('active_phase_id') or '-'),
        'next_action: {}'.format(next_action.get('summary') or '-'),
        'resume: {}'.format(payload.get('resume_command') or '-'),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_phases(phase_specs: Sequence[str]) -> List[Dict[str, object]]:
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


def _parse_phase_spec(spec: str) -> Dict[str, object]:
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


def _dedupe_phase_rows(rows: Iterable[Mapping[str, object]]) -> List[Dict[str, object]]:
    result = []
    seen = set()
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
) -> Dict[str, object]:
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
) -> List[Dict[str, object]]:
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
) -> Mapping[str, object]:
    explicit = str(next_action or '').strip()
    if explicit:
        summary = explicit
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
    return {
        'kind': 'continue' if active else 'closeout',
        'phase_id': active.get('id') if active else '',
        'summary': summary,
        'requires_human': False,
        'autocontinue_allowed': bool(allow_autocontinue),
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
    return 'longrun.{}.{}'.format(profile, stamp)


def _normalized_token_set(values: Sequence[str]) -> Tuple[str, ...]:
    return tuple(_unique_strings(_normalize_token(value, default='') for value in values))


def _normalize_token(value: object, *, default: str) -> str:
    token = str(value or '').strip().lower().replace(' ', '-').replace('_', '-')
    chars = []
    for char in token:
        if char.isalnum() or char in ('-', '.'):
            chars.append(char)
    normalized = ''.join(chars).strip('-')
    return normalized or default


def _unique_strings(values: Iterable[object]) -> List[str]:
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
        return value
    return {}


def _sequence(value: object) -> Sequence[object]:
    if isinstance(value, (list, tuple)):
        return value
    return ()
