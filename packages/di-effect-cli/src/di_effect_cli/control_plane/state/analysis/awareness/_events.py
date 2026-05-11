"""Coordination-awareness event normalization helpers.

Responsibility: normalize raw control-plane events into stable awareness event payloads.
Usage: import from sibling awareness modules that shape task and agent read models.
Boundary: pure event analysis only; no IO or mutation side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Dict
from typing import List
from typing import Mapping
from typing import Set

from di_effect_cli.control_plane.core.identity import normalize_context_refs
from di_effect_cli.control_plane.core.identity import normalize_task_ids
from di_effect_contracts.repo.events.rows import event_task_id
from di_effect_contracts.repo.events.rows import event_text
from di_effect_contracts.repo.events.rows import event_type
from di_effect_contracts.repo.events.rows import event_value
from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_core.normalize.tokens.text import first_text_token
from di_effect_core.normalize.tokens.text import text_token
from di_effect_core.normalize.tokens.text import text_token_in
from di_effect_core.normalize.tokens.text import text_token_is

from .primitives import _preview_text
from .primitives import _sorted_valid_tokens
from .primitives import _task_has_conflict
from .primitives import _valid_tokens

# ============================================================================
# Types and Constants
# ============================================================================

_SIMPLE_EVENT_VERBS = {
    'lease.acquire': 'leased',
    'task.add': 'added',
    'task.update': 'updated',
}

# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_event_entry(
    event: Dict[str, Any],
    task_reports: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    task_id = event_task_id(event)
    related_task_ids = normalize_task_ids(event_value(event, 'related_task_ids'))
    refs = normalize_context_refs(event_value(event, 'refs'))
    subject_ids = _sorted_valid_tokens(event_value(event, 'subject_ids') or [])
    related_agent_ids: Set[str] = set()
    if task_id in task_reports:
        related_agent_ids.update(_valid_tokens(task_reports[task_id].get('agent_ids')))
    for related_task_id in related_task_ids:
        related_report = task_reports.get(related_task_id) or {}
        related_agent_ids.update(_valid_tokens(related_report.get('agent_ids')))
    return {
        'event_id': event_text(event, 'event_id'),
        'ts': event_text(event, 'ts'),
        'type': event_type(event),
        'kind': _event_kind(event),
        'agent_id': _event_agent_id(event),
        'task_id': task_id,
        'related_task_ids': related_task_ids,
        'subject_ids': subject_ids,
        'refs': refs,
        'related_agent_ids': sorted(related_agent_ids),
        'summary': _event_summary(event),
    }


def _events_after_marker(
    events: List[Dict[str, Any]],
    heartbeat: Dict[str, Any],
) -> List[Dict[str, Any]]:
    observed_event_id = text_token(heartbeat.get('observed_event_id'))
    if observed_event_id:
        for index, event in enumerate(events):
            if text_token(event.get('event_id')) == observed_event_id:
                return events[index + 1 :]
    observed_ts = first_text_token(heartbeat.get('observed_ts'), heartbeat.get('ts'))
    if not observed_ts:
        return events
    return [event for event in events if text_token(event.get('ts')) > observed_ts]


def _event_relevant(
    *,
    task_id: str,
    related_task_ids: List[str],
    subject_ids: List[str],
    refs: List[str],
    relevant_task_ids: Set[str],
    relevant_subject_ids: Set[str],
    relevant_context_refs: Set[str],
) -> bool:
    return bool(
        (task_id and task_id in relevant_task_ids)
        or (related_task_ids and relevant_task_ids.intersection(related_task_ids))
        or (subject_ids and relevant_subject_ids.intersection(subject_ids))
        or (refs and relevant_context_refs.intersection(refs))
    )


def _event_severity(
    event: Dict[str, Any],
    relevant_task_ids: Set[str],
    task_reports: Dict[str, Dict[str, Any]],
) -> str:
    kind = text_token(event.get('kind'))
    raw_type = text_token(event.get('type'))
    task_id = text_token(event.get('task_id'))
    if text_token_is(kind, 'handoff'):
        return 'action'
    if text_token_in(raw_type, ('coordination.reclaimable', 'coordination.escalated')):
        return 'action'
    if text_token_is(kind, 'dependency'):
        return 'warning'
    if (
        task_id
        and task_id in relevant_task_ids
        and _task_has_conflict(task_reports.get(task_id) or {})
    ):
        return 'action'
    return 'info'


def _event_kind(event: Mapping[str, Any]) -> str:
    raw_type = text_token(event.get('type'))
    if raw_type == 'task.handoff':
        return 'handoff'
    if raw_type in ('lease.acquire', 'lease.release'):
        return 'lease'
    if raw_type in (
        'coordination.ack',
        'coordination.claim',
        'coordination.reclaimable',
        'coordination.escalated',
        'coordination.resolved',
    ):
        return 'coordination'
    if raw_type == 'note':
        note_kind = text_token(event_value(dict(event), 'kind'))
        return note_kind or 'note'
    if raw_type == 'task.move':
        return 'dependency'
    return 'activity'


def _event_summary(event: Dict[str, Any]) -> str:
    agent_id = _event_agent_id(event) or 'unknown'
    task_id = event_task_id(event)
    raw_type = event_type(event)
    if raw_type == 'task.handoff':
        return _handoff_event_summary(agent_id=agent_id, task_id=task_id)
    if raw_type == 'lease.acquire':
        return _lease_acquire_summary(event=event, agent_id=agent_id, task_id=task_id)
    if raw_type == 'lease.release':
        return _lease_release_summary(event=event, agent_id=agent_id, task_id=task_id)
    if raw_type == 'task.move':
        return _task_move_summary(event=event, agent_id=agent_id, task_id=task_id)
    if raw_type == 'note':
        return _note_event_summary(event=event, agent_id=agent_id, task_id=task_id)
    if raw_type in _SIMPLE_EVENT_VERBS:
        return _simple_event_summary(
            agent_id=agent_id,
            task_id=task_id,
            verb=_SIMPLE_EVENT_VERBS[raw_type],
        )
    coordination_builder = _COORDINATION_SUMMARY_BUILDERS.get(raw_type)
    if coordination_builder is not None:
        return coordination_builder(event, agent_id=agent_id, task_id=task_id)
    return '{} emitted {}'.format(agent_id, raw_type or 'activity')


def _handoff_event_summary(*, agent_id: str, task_id: str) -> str:
    if task_id:
        return f'{agent_id} handed off {task_id}'
    return f'{agent_id} recorded a handoff'


def _simple_event_summary(*, agent_id: str, task_id: str, verb: str) -> str:
    return '{} {} {}'.format(agent_id, verb, task_id or 'a task')


def _lease_acquire_summary(
    *,
    event: Mapping[str, Any],
    agent_id: str,
    task_id: str,
) -> str:
    summary = _simple_event_summary(agent_id=agent_id, task_id=task_id, verb='leased')
    force_override_reasons = list_tokens(event_value(dict(event), 'force_override_reasons'))
    force_note = _preview_text(event_text(dict(event), 'force_note'), limit=48)
    force_details: List[str] = []
    if force_override_reasons:
        force_details.append('force: {}'.format(', '.join(force_override_reasons[:2])))
    if force_note:
        force_details.append(f'note: {force_note}')
    if force_details:
        summary = _append_bracketed_fragment(summary, '; '.join(force_details))
    return summary


def _lease_release_summary(
    *,
    event: Mapping[str, Any],
    agent_id: str,
    task_id: str,
) -> str:
    status = event_text(dict(event), 'status')
    status_suffix = f' -> {status}' if status else ''
    return f'{agent_id} released {task_id or "a task"}{status_suffix}'


def _task_move_summary(
    *,
    event: Mapping[str, Any],
    agent_id: str,
    task_id: str,
) -> str:
    status = event_text(dict(event), 'status')
    return '{} moved {} to {}'.format(agent_id, task_id or 'a task', status or 'next')


def _coordination_scope_summary(
    *,
    base: str,
    event: Mapping[str, Any],
    task_id: str,
) -> str:
    if task_id:
        return f'{base} on {task_id}'
    return f'{base}{_event_scope_fragment(event)}'


def _append_token_fragment(summary: str, *, prefix: str, values: List[str]) -> str:
    if not values:
        return summary
    return f'{summary}{prefix}{prefix}'


def _append_scalar_fragment(summary: str, *, prefix: str, value: str) -> str:
    if not value:
        return summary
    return f'{summary}{prefix}{value}'


def _append_bracketed_fragment(summary: str, value: str) -> str:
    if not value:
        return summary
    return f'{summary} [{value}]'


def _coordination_ack_summary(
    event: Mapping[str, Any],
    *,
    agent_id: str,
    task_id: str,
) -> str:
    summary = _coordination_scope_summary(
        base=f'{agent_id} acknowledged coordination',
        event=event,
        task_id=task_id,
    )
    summary = _append_token_fragment(
        summary,
        prefix=' with ',
        values=list_tokens(event_value(dict(event), 'peer_agent_ids')),
    )
    return _append_bracketed_fragment(
        summary,
        ', '.join(list_tokens(event_value(dict(event), 'coordination_kinds'))[:2]),
    )


def _coordination_claim_summary(
    event: Mapping[str, Any],
    *,
    agent_id: str,
    task_id: str,
) -> str:
    summary = _coordination_scope_summary(
        base=f'{agent_id} claimed coordination',
        event=event,
        task_id=task_id,
    )
    summary = _append_token_fragment(
        summary,
        prefix=' with ',
        values=list_tokens(event_value(dict(event), 'peer_agent_ids')),
    )
    summary = _append_token_fragment(
        summary,
        prefix='; reclaimed from ',
        values=list_tokens(event_value(dict(event), 'reclaimed_from_agent_ids')),
    )
    return _append_bracketed_fragment(
        summary,
        ', '.join(list_tokens(event_value(dict(event), 'coordination_kinds'))[:2]),
    )


def _coordination_reclaimable_summary(
    event: Mapping[str, Any],
    *,
    agent_id: str,
    task_id: str,
) -> str:
    _ = agent_id
    summary = _coordination_scope_summary(
        base='Coordination became reclaimable',
        event=event,
        task_id=task_id,
    )
    summary = _append_token_fragment(
        summary,
        prefix=' for ',
        values=list_tokens(event_value(dict(event), 'peer_agent_ids')),
    )
    summary = _append_scalar_fragment(
        summary,
        prefix='; owner ',
        value=text_token(event_value(dict(event), 'claimed_by_agent_id')),
    )
    summary = _append_scalar_fragment(
        summary,
        prefix=' ',
        value=text_token(event_value(dict(event), 'claim_state')),
    )
    return _append_bracketed_fragment(
        summary,
        text_token(event_value(dict(event), 'coordination_kind')),
    )


def _coordination_escalated_summary(
    event: Mapping[str, Any],
    *,
    agent_id: str,
    task_id: str,
) -> str:
    _ = agent_id
    summary = _coordination_scope_summary(
        base='Coordination escalated',
        event=event,
        task_id=task_id,
    )
    summary = _append_token_fragment(
        summary,
        prefix=' for ',
        values=list_tokens(event_value(dict(event), 'peer_agent_ids')),
    )
    return _append_bracketed_fragment(
        summary,
        text_token(event_value(dict(event), 'coordination_kind')),
    )


def _coordination_resolved_summary(
    event: Mapping[str, Any],
    *,
    agent_id: str,
    task_id: str,
) -> str:
    _ = agent_id
    summary = _coordination_scope_summary(
        base='Coordination resolved',
        event=event,
        task_id=task_id,
    )
    return _append_token_fragment(
        summary,
        prefix=' for ',
        values=list_tokens(event_value(dict(event), 'peer_agent_ids')),
    )


def _note_event_summary(
    *,
    event: Mapping[str, Any],
    agent_id: str,
    task_id: str,
) -> str:
    message = _preview_text(event_text(dict(event), 'message'), limit=72)
    if task_id:
        return f'{agent_id} noted on {task_id}: {message}'
    return f'{agent_id} noted: {message}'


def _event_agent_id(event: Mapping[str, Any]) -> str:
    actor = event.get('actor')
    if isinstance(actor, dict):
        actor_id = text_token(actor.get('id'))
        if actor_id:
            return actor_id
    return text_token(event.get('agent'))


def _event_scope_fragment(event: Mapping[str, Any]) -> str:
    details: List[str] = []
    subject_ids = list_tokens(event_value(dict(event), 'subject_ids'))
    if subject_ids:
        details.append('subjects {}'.format(', '.join(subject_ids[:2])))
    refs = normalize_context_refs(event_value(dict(event), 'refs'))
    if refs:
        details.append('refs {}'.format(', '.join(refs[:2])))
    if not details:
        return ''
    return ' on {}'.format('; '.join(details))


# ============================================================================
# Module State
# ============================================================================

_CoordinationSummaryBuilder = Callable[..., str]
_COORDINATION_SUMMARY_BUILDERS: Dict[str, _CoordinationSummaryBuilder] = {
    'coordination.ack': _coordination_ack_summary,
    'coordination.claim': _coordination_claim_summary,
    'coordination.reclaimable': _coordination_reclaimable_summary,
    'coordination.escalated': _coordination_escalated_summary,
    'coordination.resolved': _coordination_resolved_summary,
}
