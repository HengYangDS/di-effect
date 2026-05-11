"""Coordination-awareness agent-view builders.

Responsibility: project normalized events and task reports into per-agent awareness views.
Usage: import from the public awareness surface while assembling one awareness snapshot.
Boundary: pure agent-view analysis only; no IO or mutation side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import List
from typing import Mapping

from di_effect_cli.control_plane.core.identity import normalize_context_refs
from di_effect_cli.control_plane.core.identity import normalize_task_ids
from di_effect_cli.control_plane.core.text import preview_tokens
from di_effect_core.normalize.tokens.sequences.text import collect_text_tokens
from di_effect_core.normalize.tokens.text import text_token

from ._events import _event_relevant
from ._events import _event_severity
from ._events import _events_after_marker
from .agent_views.state import _state_items
from .agent_views.sync import _sync_targets
from .primitives import _collect_context_refs
from .primitives import _collect_report_subject_ids
from .primitives import _collect_subject_ids
from .primitives import _heartbeat_progress_snapshot
from .primitives import _heartbeat_scope_snapshot
from .primitives import _heartbeat_stale
from .primitives import _related_task_ids
from .primitives import _task_has_conflict
from .primitives import _task_responsible_agent_id
from .primitives import _valid_tokens

# ============================================================================
# Types and Constants
# ============================================================================

_INBOX_LIMIT = 8
_SEVERITY_ORDER = {
    'action': 0,
    'warning': 1,
    'info': 2,
}

# ============================================================================
# Private Helpers
# ============================================================================


def _agent_warning_lines(view: Mapping[str, Any]) -> List[str]:
    warnings: List[str] = []
    agent_id = text_token(view.get('agent_id')) or 'unknown'
    unread_count = int(view.get('unread_count') or 0)
    if unread_count:
        warnings.append(
            'Agent {} has {} unread coordination update{}.'.format(
                agent_id,
                unread_count,
                '' if unread_count == 1 else 's',
            )
        )
    if bool(view.get('progress_stale')):
        progress_age_seconds = int(view.get('progress_age_seconds') or 0)
        if progress_age_seconds > 0:
            warnings.append(
                f'Agent {agent_id} progress is stale; last live progress update was {progress_age_seconds} seconds ago.'
            )
        else:
            warnings.append(f'Agent {agent_id} progress is stale.')
    handoff_task_ids = list(view.get('handoff_task_ids') or [])
    if handoff_task_ids:
        warnings.append(
            'Agent {} has handoff-ready tasks: {}.'.format(
                agent_id,
                preview_tokens(handoff_task_ids, overflow='ellipsis'),
            )
        )
    closeout_gap_task_ids = list(view.get('closeout_gap_task_ids') or [])
    if closeout_gap_task_ids:
        warnings.append(
            'Agent {} has handoff tasks missing closeout fields: {}.'.format(
                agent_id,
                preview_tokens(closeout_gap_task_ids, overflow='ellipsis'),
            )
        )
    break_glass_task_ids = list(view.get('break_glass_task_ids') or [])
    if break_glass_task_ids:
        warnings.append(
            'Agent {} is running active break-glass tasks: {}.'.format(
                agent_id,
                preview_tokens(break_glass_task_ids, overflow='ellipsis'),
            )
        )
    conflict_task_ids = list(view.get('conflict_task_ids') or [])
    if conflict_task_ids:
        warnings.append(
            'Agent {} has active coordination conflicts on {}.'.format(
                agent_id,
                preview_tokens(conflict_task_ids, overflow='ellipsis'),
            )
        )
    return warnings


def _merge_items(*groups: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    merged: List[Dict[str, Any]] = []
    seen = set()
    for group in groups:
        for item in group:
            key = (
                text_token(item.get('kind')),
                text_token(item.get('task_id')),
                text_token(item.get('related_agent_id')),
                text_token(item.get('summary')),
            )
            if key in seen:
                continue
            merged.append(item)
            seen.add(key)
    return merged


def _sorted_inbox(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return sorted(
        items,
        key=lambda item: (
            _SEVERITY_ORDER.get(text_token(item.get('severity')) or 'info', 99),
            str(item.get('ts') or ''),
            str(item.get('summary') or ''),
        ),
        reverse=False,
    )[:_INBOX_LIMIT]


def _break_glass_overrides(
    primary_task_ids: List[str],
    task_reports: Dict[str, Dict[str, Any]],
) -> List[Dict[str, Any]]:
    overrides: List[Dict[str, Any]] = []
    seen = set()
    for task_id in primary_task_ids:
        report = task_reports.get(task_id) or {}
        if not bool(report.get('lease_forced')):
            continue
        lease_agent_id = text_token(report.get('lease_agent_id'))
        reasons = collect_text_tokens(list(report.get('lease_force_override_reasons') or []))
        force_note = text_token(report.get('lease_force_note'))
        key = (task_id, lease_agent_id, tuple(reasons), force_note)
        if key in seen:
            continue
        payload: Dict[str, Any] = {'task_id': task_id}
        if lease_agent_id:
            payload['agent_id'] = lease_agent_id
        if reasons:
            payload['reasons'] = reasons
        if force_note:
            payload['force_note'] = force_note
        overrides.append(payload)
        seen.add(key)
    return overrides


def _tail_close_plans(
    primary_task_ids: List[str],
    task_reports: Dict[str, Dict[str, Any]],
) -> List[Dict[str, Any]]:
    plans: List[Dict[str, Any]] = []
    for task_id in primary_task_ids:
        report = task_reports.get(task_id) or {}
        closeout_plan = report.get('closeout_plan')
        closeout_plan = closeout_plan if isinstance(closeout_plan, dict) else {}
        state = text_token(closeout_plan.get('state'))
        if not closeout_plan or not state or state == 'handoff-ready':
            continue
        plan = {
            'task_id': task_id,
            'state': state,
            'label': text_token(closeout_plan.get('label')),
            'next_action': text_token(closeout_plan.get('next_action')),
            'closeout_gap_fields': collect_text_tokens(
                list(closeout_plan.get('closeout_gap_fields') or [])
            ),
            'proof_commands': collect_text_tokens(list(closeout_plan.get('proof_commands') or [])),
            'closeout_commands': collect_text_tokens(
                list(closeout_plan.get('closeout_commands') or [])
            ),
            'break_glass_note': text_token(closeout_plan.get('break_glass_note')),
        }
        plans.append({key: value for key, value in plan.items() if value not in ('', [])})
    plans.sort(
        key=lambda item: (
            text_token(item.get('state')),
            text_token(item.get('task_id')),
        )
    )
    return plans


def _build_agent_view(
    agent_id: str,
    tasks: Dict[str, Dict[str, Any]],
    leases: Dict[str, Dict[str, Any]],
    events: List[Dict[str, Any]],
    task_reports: Dict[str, Dict[str, Any]],
    heartbeat: Dict[str, Any],
) -> Dict[str, Any]:
    heartbeat_scope = _heartbeat_scope_snapshot(heartbeat)
    heartbeat_progress = _heartbeat_progress_snapshot(heartbeat)
    responsible_task_ids = sorted(
        [task_id for task_id, task in tasks.items() if _task_responsible_agent_id(task) == agent_id]
    )
    active_task_ids = list(heartbeat_scope['active_task_ids'])
    if not active_task_ids:
        active_task_ids = [
            task_id
            for task_id, lease in sorted(leases.items())
            if text_token(lease.get('agent')) == agent_id and not bool(lease.get('stale'))
        ]
    coordination_task_ids = list(heartbeat_scope['coordination_task_ids'])
    primary_task_ids = collect_text_tokens(
        active_task_ids, coordination_task_ids, responsible_task_ids
    )
    related_task_ids = _related_task_ids(primary_task_ids, task_reports)
    relevant_task_ids = collect_text_tokens(primary_task_ids, related_task_ids)
    relevant_subject_ids = collect_text_tokens(
        _collect_subject_ids(primary_task_ids, tasks),
        heartbeat_scope['active_subject_ids'],
        heartbeat_scope['coordination_subject_ids'],
    )
    relevant_context_refs = collect_text_tokens(
        _collect_context_refs(primary_task_ids, tasks),
        heartbeat_scope['active_context_refs'],
        heartbeat_scope['coordination_context_refs'],
    )
    recent_items = _recent_event_items(
        agent_id=agent_id,
        events=events,
        relevant_task_ids=relevant_task_ids,
        relevant_subject_ids=relevant_subject_ids,
        relevant_context_refs=relevant_context_refs,
        task_reports=task_reports,
        heartbeat=heartbeat,
    )
    state_items = _state_items(
        agent_id=agent_id,
        primary_task_ids=primary_task_ids,
        task_reports=task_reports,
    )
    sync_targets = _sync_targets(
        agent_id=agent_id,
        primary_task_ids=primary_task_ids,
        relevant_subject_ids=relevant_subject_ids,
        relevant_context_refs=relevant_context_refs,
        task_reports=task_reports,
        recent_items=recent_items,
    )
    conflict_task_ids = sorted(
        {
            task_id
            for task_id in primary_task_ids
            if _task_has_conflict(task_reports.get(task_id) or {})
        }
    )
    handoff_task_ids = sorted(
        {
            task_id
            for task_id in primary_task_ids
            if bool((task_reports.get(task_id) or {}).get('handoff_ready'))
        }
    )
    closeout_gap_task_ids = sorted(
        {
            task_id
            for task_id in primary_task_ids
            if list((task_reports.get(task_id) or {}).get('closeout_gap_fields') or [])
        }
    )
    break_glass_overrides = _break_glass_overrides(primary_task_ids, task_reports)
    break_glass_task_ids = [
        text_token(item.get('task_id'))
        for item in break_glass_overrides
        if text_token(item.get('task_id'))
    ]
    tail_close_plans = _tail_close_plans(primary_task_ids, task_reports)
    tail_close_task_ids = [
        text_token(item.get('task_id'))
        for item in tail_close_plans
        if text_token(item.get('task_id'))
    ]
    inbox = _sorted_inbox(_merge_items(state_items, recent_items))
    view = {
        'agent_id': agent_id,
        'heartbeat_present': bool(heartbeat),
        'active_task_ids': active_task_ids,
        'coordination_task_ids': coordination_task_ids,
        'active_subject_ids': heartbeat_scope['active_subject_ids'],
        'active_context_refs': heartbeat_scope['active_context_refs'],
        'coordination_subject_ids': heartbeat_scope['coordination_subject_ids'],
        'coordination_context_refs': heartbeat_scope['coordination_context_refs'],
        'responsible_task_ids': responsible_task_ids,
        'related_task_ids': related_task_ids,
        **heartbeat_progress,
        'observed_event_id': text_token(heartbeat.get('observed_event_id')),
        'observed_ts': text_token(heartbeat.get('observed_ts') or heartbeat.get('ts')),
        'stale': _heartbeat_stale(heartbeat),
        'unread_count': len(recent_items),
        'conflict_task_ids': conflict_task_ids,
        'handoff_task_ids': handoff_task_ids,
        'closeout_gap_task_ids': closeout_gap_task_ids,
        'break_glass_task_ids': break_glass_task_ids,
        'break_glass_overrides': break_glass_overrides,
        'tail_close_task_ids': tail_close_task_ids,
        'tail_close_plans': tail_close_plans,
        'sync_targets': sync_targets,
        'inbox': inbox,
    }
    view['_recent_items'] = recent_items
    view['_warning_lines'] = _agent_warning_lines(view)
    return view


def _recent_event_items(
    *,
    agent_id: str,
    events: List[Dict[str, Any]],
    relevant_task_ids: List[str],
    relevant_subject_ids: List[str],
    relevant_context_refs: List[str],
    task_reports: Dict[str, Dict[str, Any]],
    heartbeat: Dict[str, Any],
) -> List[Dict[str, Any]]:
    unread_events = _events_after_marker(events, heartbeat)
    items: List[Dict[str, Any]] = []
    relevant_task_id_set = set(relevant_task_ids)
    relevant_subject_id_set = set(relevant_subject_ids)
    relevant_context_ref_set = set(relevant_context_refs)
    for event in unread_events:
        event_agent_id = text_token(event.get('agent_id'))
        if event_agent_id == agent_id:
            continue
        task_id = text_token(event.get('task_id'))
        related_task_ids = normalize_task_ids(event.get('related_task_ids'))
        subject_ids = collect_text_tokens(
            _collect_report_subject_ids(
                collect_text_tokens([task_id], related_task_ids), task_reports
            ),
            _valid_tokens(event.get('subject_ids') or []),
        )
        refs = normalize_context_refs(event.get('refs'))
        if not _event_relevant(
            task_id=task_id,
            related_task_ids=related_task_ids,
            subject_ids=subject_ids,
            refs=refs,
            relevant_task_ids=relevant_task_id_set,
            relevant_subject_ids=relevant_subject_id_set,
            relevant_context_refs=relevant_context_ref_set,
        ):
            continue
        items.append(
            {
                'kind': event.get('kind') or 'activity',
                'severity': _event_severity(event, relevant_task_id_set, task_reports),
                'task_id': task_id,
                'related_task_ids': related_task_ids,
                'subject_ids': subject_ids,
                'refs': refs,
                'related_agent_id': event_agent_id,
                'ts': text_token(event.get('ts')),
                'summary': text_token(event.get('summary')),
                'event_id': text_token(event.get('event_id')),
                'type': text_token(event.get('type')),
            }
        )
    return items
