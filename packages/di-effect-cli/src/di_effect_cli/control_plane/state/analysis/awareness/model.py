"""Control-plane coordination awareness read model.

Responsibility: collapse shared task and event state into agent-centric coordination awareness.
Usage: import from status, diagnostics, or board surfaces that need collaboration visibility.
Boundary: pure analysis only; no IO or mutation side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_core.normalize.tokens.sequences.text import collect_text_tokens
from di_effect_core.normalize.tokens.sequences.text import sorted_text_tokens
from di_effect_core.normalize.tokens.sequences.text import text_tokens
from di_effect_core.normalize.tokens.text import text_token

from ._agent_views import _build_agent_view
from ._events import _normalize_event_entry
from ._task_reports import _build_task_reports
from .primitives import _collect_context_refs
from .primitives import _collect_report_context_refs
from .primitives import _collect_report_subject_ids
from .primitives import _collect_subject_ids
from .primitives import _event_sync_reasons
from .primitives import _event_task_ids
from .primitives import _heartbeat_stale
from .primitives import _sorted_reasons
from .primitives import _task_responsible_agent_id

# ============================================================================
# Types and Constants
# ============================================================================

_RECENT_EVENT_LIMIT = 10
_COORDINATION_ACTION_SEVERITY_ORDER = {
    'blocking': 0,
    'action': 1,
    'notice': 2,
}
_COORDINATION_ACTION_KIND_ORDER = {
    'stalled-observation-gap': 0,
    'handoff-observation-gap': 1,
    'pending-observation-gap': 2,
    'handoff-sync': 3,
    'dependency-sync': 4,
    'conflict-sync': 5,
    'shared-scope-sync': 6,
}

# ============================================================================
# Public API
# ============================================================================


def latest_event_marker(events: List[Dict[str, Any]]) -> Dict[str, str]:
    """Return the latest stable event marker from one event stream."""
    if not events:
        return {'event_id': '', 'ts': ''}
    latest = events[-1]
    return {
        'event_id': text_token(latest.get('event_id')),
        'ts': text_token(latest.get('ts')),
    }


def agent_presence_context(
    agent_id: str,
    tasks: Dict[str, Dict[str, Any]],
    leases: Dict[str, Dict[str, Any]],
) -> Dict[str, List[str]]:
    """Return active-task context used when refreshing one agent heartbeat."""
    if not text_token(agent_id):
        return {
            'active_task_ids': [],
            'active_subject_ids': [],
            'active_context_refs': [],
        }
    active_task_ids = [
        task_id
        for task_id, lease in sorted(leases.items())
        if text_token(lease.get('agent')) == agent_id and not bool(lease.get('stale'))
    ]
    subject_ids = _collect_subject_ids(active_task_ids, tasks)
    context_refs = _collect_context_refs(active_task_ids, tasks)
    return {
        'active_task_ids': active_task_ids,
        'active_subject_ids': subject_ids,
        'active_context_refs': context_refs,
    }


def build_coordination_awareness(
    tasks: Dict[str, Dict[str, Any]],
    leases: Dict[str, Dict[str, Any]],
    events: List[Dict[str, Any]],
    coordination: Dict[str, Any],
    heartbeats: List[Dict[str, Any]],
    *,
    paths: object = None,
    task_executions: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Build one agent-centric coordination awareness snapshot."""
    task_reports = _build_task_reports(
        tasks,
        leases,
        coordination,
        events,
        heartbeats,
        paths=paths,
        task_executions=task_executions,
    )
    normalized_events = [_normalize_event_entry(event, task_reports) for event in events]
    heartbeats_by_agent = {
        agent_id: dict(payload)
        for agent_id, payload in (
            (text_token(heartbeat.get('agent_id')), heartbeat) for heartbeat in heartbeats
        )
        if agent_id
    }
    agents: Dict[str, Dict[str, Any]] = {}
    warnings: List[str] = []
    for agent_id in sorted(_agent_ids(tasks, leases, heartbeats)):
        heartbeat = heartbeats_by_agent.get(agent_id) or {}
        view = _build_agent_view(
            agent_id,
            tasks,
            leases,
            normalized_events,
            task_reports,
            heartbeat,
        )
        view['directive_id'] = text_token(heartbeat.get('directive_id'))
        view['directive_revision'] = max(0, int_token(heartbeat.get('directive_revision')))
        agents[agent_id] = view
        warnings.extend(view.pop('_warning_lines', []))
    _apply_observation_gap_targets(agents)
    sync_edges = _build_sync_edges(agents)
    coordination_actions = _build_coordination_actions(sync_edges)
    summary = {
        'tracked_agents': len(agents),
        'active_agents': len(
            [heartbeat for heartbeat in heartbeats if not _heartbeat_stale(heartbeat)]
        ),
        'agents_with_progress': len(
            [view for view in agents.values() if bool(view.get('progress_present'))]
        ),
        'agents_with_stale_progress': len(
            [view for view in agents.values() if bool(view.get('progress_stale'))]
        ),
        'agents_with_unread': len(
            [view for view in agents.values() if int(view.get('unread_count') or 0) > 0]
        ),
        'pending_handoffs': len(
            {
                task_id
                for view in agents.values()
                for task_id in list(view.get('handoff_task_ids') or [])
                if text_token(task_id)
            }
        ),
        'pending_closeout_gaps': len(
            {
                task_id
                for view in agents.values()
                for task_id in list(view.get('closeout_gap_task_ids') or [])
                if text_token(task_id)
            }
        ),
        'active_break_glass_tasks': len(
            {
                task_id
                for task_id, lease in leases.items()
                if not bool(lease.get('stale'))
                and (
                    bool(lease.get('forced'))
                    or bool(list(lease.get('force_override_reasons') or []))
                )
            }
        ),
        'pending_conflicts': len(
            {
                task_id
                for view in agents.values()
                for task_id in list(view.get('conflict_task_ids') or [])
                if text_token(task_id)
            }
        ),
        'pending_observation_gaps': sum(
            int(edge.get('pending_observation_gaps') or 0) for edge in sync_edges
        ),
        'stalled_observation_gaps': sum(
            int(edge.get('pending_observation_gaps') or 0)
            for edge in sync_edges
            if text_token(edge.get('observation_gap_state')) == 'stalled'
        ),
        'sync_targets': len(sync_edges),
    }
    return {
        'summary': summary,
        'agents': agents,
        'tasks': task_reports,
        '_activity_index': _build_activity_index(normalized_events, task_reports),
        'sync_edges': sync_edges,
        'coordination_actions': coordination_actions,
        'recent_events': normalized_events[-_RECENT_EVENT_LIMIT:],
        'warnings': collect_text_tokens(warnings),
    }


def coordination_action_is_actionable_for_agent(
    action: Dict[str, Any],
    *,
    agent_id: str,
) -> bool:
    """Return whether one coordination action currently requires this agent to act."""
    agent_token = text_token(agent_id)
    if not agent_token:
        return False
    kind = text_token(action.get('kind'))
    if kind in (
        'stalled-observation-gap',
        'handoff-observation-gap',
        'pending-observation-gap',
    ):
        pending_observation_agent_ids = set(
            text_tokens(action.get('pending_observation_agent_ids'))
        )
        if pending_observation_agent_ids:
            return agent_token in pending_observation_agent_ids
    agent_ids = set(text_tokens(action.get('agent_ids')))
    return not agent_ids or agent_token in agent_ids


# ============================================================================
# Private Helpers
# ============================================================================


def _agent_ids(
    tasks: Dict[str, Dict[str, Any]],
    leases: Dict[str, Dict[str, Any]],
    heartbeats: List[Dict[str, Any]],
) -> Set[str]:
    agent_ids: Set[str] = set()
    for task in tasks.values():
        responsible_agent_id = _task_responsible_agent_id(task)
        if responsible_agent_id:
            agent_ids.add(responsible_agent_id)
    for lease in leases.values():
        agent_id = text_token(lease.get('agent'))
        if agent_id and agent_id != 'unknown':
            agent_ids.add(agent_id)
    for heartbeat in heartbeats:
        agent_id = text_token(heartbeat.get('agent_id'))
        if agent_id:
            agent_ids.add(agent_id)
    return agent_ids


def _apply_observation_gap_targets(agents: Dict[str, Dict[str, Any]]) -> None:
    for observer_agent_id, observer_view in agents.items():
        recent_items = list(observer_view.pop('_recent_items', []) or [])
        for item in recent_items:
            source_agent_id = text_token(item.get('related_agent_id'))
            if not source_agent_id or source_agent_id == observer_agent_id:
                continue
            source_view = agents.get(source_agent_id)
            if not isinstance(source_view, dict):
                continue
            _merge_peer_observation_gap(
                source_view,
                peer_agent_id=observer_agent_id,
                item=item,
            )
    for view in agents.values():
        view.pop('_recent_items', None)


def _merge_peer_observation_gap(
    source_view: Dict[str, Any],
    *,
    peer_agent_id: str,
    item: Dict[str, Any],
) -> None:
    sync_targets = list(source_view.get('sync_targets') or [])
    target: Optional[Dict[str, Any]] = None
    for candidate in sync_targets:
        if text_token(candidate.get('agent_id')) == peer_agent_id:
            target = candidate
            break
    if target is None:
        target = {
            'agent_id': peer_agent_id,
            'task_ids': [],
            'reasons': [],
        }
        sync_targets.append(target)
        source_view['sync_targets'] = sync_targets
    task_ids = _event_task_ids(item)
    reasons = collect_text_tokens(
        target.get('reasons'),
        _event_sync_reasons(item, include_subject=True),
    )
    event_id = text_token(item.get('event_id'))
    target['task_ids'] = collect_text_tokens(target.get('task_ids'), task_ids)
    if not task_ids:
        target['subject_ids'] = collect_text_tokens(
            target.get('subject_ids'),
            item.get('subject_ids'),
        )
        target['context_refs'] = collect_text_tokens(
            target.get('context_refs'),
            item.get('refs'),
        )
    target['reasons'] = _sorted_reasons(reasons)
    if task_ids:
        target['peer_unread_task_ids'] = collect_text_tokens(
            target.get('peer_unread_task_ids'),
            task_ids,
        )
    if event_id:
        target['peer_unread_event_ids'] = collect_text_tokens(
            target.get('peer_unread_event_ids'),
            [event_id],
        )
    unread_event_ids = text_tokens(target.get('peer_unread_event_ids'))
    if unread_event_ids:
        target['peer_unread_count'] = len(unread_event_ids)
    sync_targets.sort(key=lambda candidate: text_token(candidate.get('agent_id')))


def _build_sync_edges(agents: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    indexed_edges: Dict[tuple, Dict[str, Any]] = {}
    for agent_id, view in agents.items():
        _merge_agent_sync_edges(indexed_edges, agents, agent_id, view)
    edges = [_finalize_sync_edge(edge) for edge in indexed_edges.values()]
    edges.sort(
        key=lambda edge: (
            text_token(edge.get('direction')),
            tuple(edge.get('agent_ids') or []),
            tuple(edge.get('task_ids') or []),
        )
    )
    return edges


def _merge_agent_sync_edges(
    indexed_edges: Dict[tuple, Dict[str, Any]],
    agents: Dict[str, Dict[str, Any]],
    agent_id: str,
    view: Dict[str, Any],
) -> None:
    """Merge one agent view's sync targets into indexed edge buckets."""
    for target in list(view.get('sync_targets') or []):
        peer_agent_id = text_token(target.get('agent_id'))
        if not peer_agent_id:
            continue
        task_ids, subject_ids, context_refs, reasons = _sync_edge_target_fields(target)
        pair = tuple(sorted([agent_id, peer_agent_id]))
        edge = indexed_edges.setdefault(
            _sync_edge_key(pair, task_ids, subject_ids, context_refs, reasons),
            _sync_edge_seed(pair, task_ids),
        )
        edge['subject_ids'].update(subject_ids)
        edge['context_refs'].update(context_refs)
        edge['reasons'].update(reasons)
        edge['directions'].add(f'{agent_id}->{peer_agent_id}')
        _merge_sync_edge_observation_gap(edge, agents, peer_agent_id, target)


def _sync_edge_target_fields(
    target: Dict[str, Any],
) -> Tuple[List[str], List[str], List[str], List[str]]:
    """Return normalized sync-edge target fields."""
    return (
        collect_text_tokens(
            target.get('task_ids'),
            target.get('peer_unread_task_ids'),
        ),
        collect_text_tokens(target.get('subject_ids')),
        collect_text_tokens(target.get('context_refs')),
        _sorted_reasons(target.get('reasons')),
    )


def _sync_edge_key(
    pair: tuple,
    task_ids: List[str],
    subject_ids: List[str],
    context_refs: List[str],
    reasons: List[str],
) -> tuple:
    """Return the indexing key for one sync edge."""
    if task_ids:
        return (pair, tuple(task_ids))
    return (pair, tuple(subject_ids), tuple(context_refs), tuple(reasons))


def _sync_edge_seed(pair: tuple, task_ids: List[str]) -> Dict[str, Any]:
    """Return the initial mutable bucket for one sync edge."""
    return {
        'agent_ids': list(pair),
        'task_ids': task_ids,
        'subject_ids': set(),
        'context_refs': set(),
        'reasons': set(),
        'directions': set(),
        'pending_observation_gaps': 0,
        'pending_observation_agent_ids': set(),
        'pending_observation_gap_counts': {},
        'stale_observation_agent_ids': set(),
    }


def _merge_sync_edge_observation_gap(
    edge: Dict[str, Any],
    agents: Dict[str, Dict[str, Any]],
    peer_agent_id: str,
    target: Dict[str, Any],
) -> None:
    """Merge unread observation-gap metadata into one sync edge."""
    pending_observation_gaps = max(0, int_token(target.get('peer_unread_count')))
    edge['pending_observation_gaps'] += pending_observation_gaps
    if pending_observation_gaps <= 0:
        return
    edge['pending_observation_agent_ids'].add(peer_agent_id)
    gap_counts = edge.get('pending_observation_gap_counts')
    gap_counts = gap_counts if isinstance(gap_counts, dict) else {}
    gap_counts[peer_agent_id] = int(gap_counts.get(peer_agent_id) or 0) + pending_observation_gaps
    edge['pending_observation_gap_counts'] = gap_counts
    peer_view = agents.get(peer_agent_id)
    peer_view = peer_view if isinstance(peer_view, dict) else {}
    if bool(peer_view.get('stale')):
        edge['stale_observation_agent_ids'].add(peer_agent_id)


def _finalize_sync_edge(edge: Dict[str, Any]) -> Dict[str, Any]:
    """Return one normalized sync-edge payload."""
    directions = sorted(edge['directions'])
    payload = {
        'agent_ids': list(edge.get('agent_ids') or []),
        'task_ids': list(edge.get('task_ids') or []),
        'reasons': _sorted_reasons(edge.get('reasons') or []),
        'direction': 'mutual' if len(directions) > 1 else (directions[0] if directions else ''),
    }
    _apply_taskless_scope_payload(edge, payload)
    _apply_sync_edge_observation_payload(edge, payload)
    return payload


def _apply_taskless_scope_payload(edge: Dict[str, Any], payload: Dict[str, Any]) -> None:
    """Apply subject/context scope when one sync payload has no task ids."""
    if payload.get('task_ids'):
        return
    subject_ids = sorted_text_tokens(edge.get('subject_ids') or [])
    context_refs = sorted_text_tokens(edge.get('context_refs') or [])
    if subject_ids:
        payload['subject_ids'] = subject_ids
    if context_refs:
        payload['context_refs'] = context_refs


def _apply_sync_edge_observation_payload(edge: Dict[str, Any], payload: Dict[str, Any]) -> None:
    """Apply observation-gap metadata to one sync-edge payload."""
    pending_observation_gaps = int(edge.get('pending_observation_gaps') or 0)
    if pending_observation_gaps <= 0:
        return
    stale_observation_agent_ids = sorted(edge.get('stale_observation_agent_ids') or [])
    payload['pending_observation_gaps'] = pending_observation_gaps
    payload['pending_observation_agent_ids'] = sorted(
        edge.get('pending_observation_agent_ids') or []
    )
    pending_observation_gap_counts = _pending_observation_gap_counts(edge)
    if pending_observation_gap_counts:
        payload['pending_observation_gap_counts'] = pending_observation_gap_counts
    if stale_observation_agent_ids:
        payload['stale_observation_agent_ids'] = stale_observation_agent_ids
    payload['observation_gap_state'] = _sync_edge_observation_gap_state(
        payload['reasons'],
        stale_observation_agent_ids=stale_observation_agent_ids,
    )


def _pending_observation_gap_counts(edge: Dict[str, Any]) -> Dict[str, int]:
    """Return normalized pending observation-gap counts keyed by agent id."""
    counts = {
        text_token(agent_id): int_token(count)
        for agent_id, count in dict(edge.get('pending_observation_gap_counts') or {}).items()
        if text_token(agent_id) and int_token(count) > 0
    }
    return {agent_id: counts[agent_id] for agent_id in sorted(counts)}


def _sync_edge_observation_gap_state(
    reasons: List[str],
    *,
    stale_observation_agent_ids: List[str],
) -> str:
    if stale_observation_agent_ids:
        return 'stalled'
    if 'handoff' in set(reasons):
        return 'handoff-pending'
    return 'pending'


def _build_coordination_actions(sync_edges: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    actions: List[Dict[str, Any]] = []
    for edge in sync_edges:
        actions.extend(_coordination_actions_from_sync_edge(edge))
    actions.sort(
        key=lambda action: (
            _COORDINATION_ACTION_SEVERITY_ORDER.get(
                text_token(action.get('severity')),
                len(_COORDINATION_ACTION_SEVERITY_ORDER),
            ),
            _COORDINATION_ACTION_KIND_ORDER.get(
                text_token(action.get('kind')),
                len(_COORDINATION_ACTION_KIND_ORDER),
            ),
            tuple(action.get('agent_ids') or []),
            tuple(action.get('task_ids') or []),
        )
    )
    return actions


def _observation_gap_actions(
    edge: Dict[str, Any],
    reasons: List[str],
    base_payload: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Return per-agent observation-gap actions for one sync edge."""
    stale_observation_agent_ids = set(text_tokens(edge.get('stale_observation_agent_ids')))
    pending_observation_gap_counts = _pending_observation_gap_counts(edge)
    pending_observation_agent_ids = sorted(text_tokens(edge.get('pending_observation_agent_ids')))
    return [
        _pending_observation_gap_action(
            base_payload,
            pending_agent_id=pending_agent_id,
            pending_observation_gap_counts=pending_observation_gap_counts,
            stale_observation_agent_ids=stale_observation_agent_ids,
            reasons=reasons,
        )
        for pending_agent_id in pending_observation_agent_ids
    ]


def _pending_observation_gap_action(
    base_payload: Dict[str, Any],
    *,
    pending_agent_id: str,
    pending_observation_gap_counts: Dict[str, int],
    stale_observation_agent_ids: Set[str],
    reasons: List[str],
) -> Dict[str, Any]:
    """Return one per-agent observation-gap action payload."""
    payload = dict(base_payload)
    payload['pending_observation_gaps'] = (
        int(pending_observation_gap_counts.get(pending_agent_id) or 0) or 1
    )
    payload['pending_observation_agent_ids'] = [pending_agent_id]
    stale_for_payload = (
        [pending_agent_id] if pending_agent_id in stale_observation_agent_ids else []
    )
    observation_gap_state = _sync_edge_observation_gap_state(
        reasons,
        stale_observation_agent_ids=stale_for_payload,
    )
    if stale_for_payload:
        payload['stale_observation_agent_ids'] = stale_for_payload
    payload['observation_gap_state'] = observation_gap_state or 'pending'
    kind, severity = _observation_gap_action_identity(observation_gap_state)
    payload['kind'] = kind
    payload['severity'] = severity
    return payload


def _observation_gap_action_identity(observation_gap_state: str) -> Tuple[str, str]:
    """Return the action kind and severity for one observation-gap state."""
    if observation_gap_state == 'stalled':
        return 'stalled-observation-gap', 'blocking'
    if observation_gap_state == 'handoff-pending':
        return 'handoff-observation-gap', 'action'
    return 'pending-observation-gap', 'action'


def _steady_sync_actions(
    edge: Dict[str, Any],
    reasons: List[str],
    base_payload: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Return non-observation-gap sync actions for one edge."""
    payload = dict(base_payload)
    reason_set = set(reasons)
    if 'handoff' in reason_set:
        payload['kind'] = 'handoff-sync'
        payload['severity'] = 'action'
        return [payload]
    if {'dependency', 'dependent'}.intersection(reason_set):
        payload['kind'] = 'dependency-sync'
        payload['severity'] = 'action'
        return [payload]
    if {'overlap', 'shared-file', 'checkout'}.intersection(reason_set):
        payload['kind'] = 'conflict-sync'
        payload['severity'] = 'action'
        return [payload]
    if reasons or list(edge.get('task_ids') or []):
        payload['kind'] = 'shared-scope-sync'
        payload['severity'] = 'notice'
        return [payload]
    return []


def _coordination_actions_from_sync_edge(edge: Dict[str, Any]) -> List[Dict[str, Any]]:
    reasons = _sorted_reasons(list(edge.get('reasons') or []))
    base_payload = {
        'agent_ids': list(edge.get('agent_ids') or []),
        'task_ids': list(edge.get('task_ids') or []),
        'reasons': reasons,
        'direction': text_token(edge.get('direction')),
    }
    _apply_taskless_scope_payload(edge, base_payload)
    if int(edge.get('pending_observation_gaps') or 0) > 0:
        return _observation_gap_actions(edge, reasons, base_payload)
    return _steady_sync_actions(edge, reasons, base_payload)


def _build_activity_index(
    normalized_events: List[Dict[str, Any]],
    task_reports: Dict[str, Dict[str, Any]],
) -> Dict[str, List[Dict[str, Any]]]:
    activity_index: Dict[str, List[Dict[str, Any]]] = {}
    for event in normalized_events:
        agent_id = text_token(event.get('agent_id'))
        event_ts = text_token(event.get('ts'))
        if not agent_id or not event_ts:
            continue
        task_ids = _event_task_ids(event)
        subject_ids = _collect_report_subject_ids(task_ids, task_reports)
        context_refs = _collect_report_context_refs(task_ids, task_reports)
        subject_ids = collect_text_tokens(subject_ids, list(event.get('subject_ids') or []))
        context_refs = collect_text_tokens(context_refs, list(event.get('refs') or []))
        activity_index.setdefault(agent_id, []).append(
            {
                'ts': event_ts,
                'task_ids': task_ids,
                'subject_ids': subject_ids,
                'context_refs': context_refs,
            }
        )
    return activity_index
