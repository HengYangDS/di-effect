"""Shared agent-observation and presence refresh helpers.

Responsibility: update heartbeat presence and observed coordination markers consistently.
Usage: call from command surfaces after reads or mutations that should refresh collaboration state.
Boundary: writes heartbeat state only; does not render reports or mutate task/event storage.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.control_plane.core.identity import normalize_context_refs
from di_effect_cli.control_plane.core.identity import normalize_task_ids
from di_effect_cli.control_plane.payload.coercion import object_record_map
from di_effect_cli.control_plane.state.analysis.awareness.model import agent_presence_context
from di_effect_cli.control_plane.state.analysis.awareness.model import build_coordination_awareness
from di_effect_cli.control_plane.state.analysis.awareness.model import latest_event_marker
from di_effect_cli.control_plane.state.runtime.agent_observation.progress import (
    _with_projected_progress,
)
from di_effect_cli.control_plane.state.runtime.agent_observation.snapshot import _agent_heartbeat
from di_effect_cli.control_plane.state.runtime.agent_observation.snapshot import (
    _context_refs_for_tasks,
)
from di_effect_cli.control_plane.state.runtime.agent_observation.snapshot import (
    _coordination_task_reports,
)
from di_effect_cli.control_plane.state.runtime.agent_observation.snapshot import (
    _subject_ids_for_tasks,
)
from di_effect_cli.control_plane.state.runtime.coordination import enrich_coordination_awareness
from di_effect_cli.control_plane.state.runtime.presence import write_agent_heartbeat
from di_effect_core.normalize.tokens.sequences.lists import merge_list_tokens
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Public API
# ============================================================================


def refresh_agent_presence(
    agent_id: str,
    snapshot: object,
    *,
    coordination_task_ids: object = (),
    extra_context_refs: object = (),
    explicit_progress: Optional[Dict[str, object]] = None,
    enforce_single_writer: bool = True,
) -> None:
    """Refresh one agent heartbeat without advancing the observed event marker."""
    heartbeat_kwargs = project_agent_observation(
        agent_id,
        snapshot,
        coordination_task_ids=coordination_task_ids,
        extra_context_refs=extra_context_refs,
    )
    token = str(agent_id or '').strip()
    heartbeat_kwargs = _preserve_existing_observation_focus(snapshot, token, heartbeat_kwargs)
    heartbeat_kwargs.update(_existing_observed_marker(snapshot, token))
    heartbeat_kwargs = _with_projected_progress(
        snapshot,
        token,
        heartbeat_kwargs,
        explicit_progress=explicit_progress,
    )
    write_agent_heartbeat(
        token,
        paths=getattr(snapshot, 'paths', None),
        updates=heartbeat_kwargs,
        enforce_single_writer=enforce_single_writer,
    )


def ack_agent_observation(
    agent_id: str,
    snapshot: object,
    *,
    coordination_task_ids: object = (),
    extra_context_refs: object = (),
) -> None:
    """Refresh one agent heartbeat and acknowledge the latest observed coordination marker."""
    heartbeat_kwargs = project_agent_observation(
        agent_id,
        snapshot,
        coordination_task_ids=coordination_task_ids,
        extra_context_refs=extra_context_refs,
    )
    marker = latest_event_marker(mapping_sequence(getattr(snapshot, 'events', [])))
    heartbeat_kwargs['observed_event_id'] = marker.get('event_id', '')
    heartbeat_kwargs['observed_ts'] = marker.get('ts', '')
    heartbeat_kwargs = _with_projected_progress(
        snapshot, str(agent_id or '').strip(), heartbeat_kwargs
    )
    write_agent_heartbeat(
        str(agent_id or '').strip(),
        paths=getattr(snapshot, 'paths', None),
        updates=heartbeat_kwargs,
    )


def project_agent_observation(
    agent_id: str,
    snapshot: object,
    *,
    coordination_task_ids: object,
    extra_context_refs: object,
) -> Dict[str, object]:
    """Return one normalized heartbeat payload for the agent's current observation state."""
    token = str(agent_id or '').strip()
    if not token:
        return {}
    tasks = object_record_map(getattr(snapshot, 'tasks', {}))
    leases = object_record_map(getattr(snapshot, 'leases', {}))
    presence = agent_presence_context(token, tasks, leases)
    active_task_ids = merge_list_tokens(presence.get('active_task_ids'))
    focus_task_ids = _effective_coordination_task_ids(
        snapshot,
        token,
        active_task_ids=active_task_ids,
        extra_task_ids=coordination_task_ids,
    )
    active_subject_ids = _subject_ids_for_tasks(tasks, active_task_ids)
    active_context_refs = _context_refs_for_tasks(tasks, active_task_ids)
    coordination_subject_ids = merge_list_tokens(
        _retained_coordination_subject_ids(snapshot, token),
        _subject_ids_for_tasks(tasks, focus_task_ids),
    )
    coordination_context_refs = merge_list_tokens(
        _retained_coordination_context_refs(snapshot, token),
        _context_refs_for_tasks(tasks, focus_task_ids),
        normalize_context_refs(extra_context_refs),
    )
    return {
        'active_task_ids': active_task_ids,
        'coordination_task_ids': focus_task_ids,
        'active_subject_ids': active_subject_ids,
        'active_context_refs': active_context_refs,
        'coordination_subject_ids': coordination_subject_ids,
        'coordination_context_refs': coordination_context_refs,
    }


def project_agent_awareness(
    agent_id: str,
    snapshot: object,
    *,
    coordination_task_ids: object,
    extra_context_refs: object,
) -> Dict[str, object]:
    """Return one rebuilt awareness snapshot for the agent's projected current observation."""
    token = str(agent_id or '').strip()
    base_awareness = getattr(snapshot, 'awareness', {})
    if not token:
        return base_awareness if isinstance(base_awareness, dict) else {}
    heartbeats = _project_snapshot_heartbeats(
        token,
        snapshot,
        coordination_task_ids=coordination_task_ids,
        extra_context_refs=extra_context_refs,
    )
    tasks = object_record_map(getattr(snapshot, 'tasks', {}))
    leases = object_record_map(getattr(snapshot, 'leases', {}))
    return enrich_coordination_awareness(
        build_coordination_awareness(
            tasks,
            leases,
            mapping_sequence(getattr(snapshot, 'events', [])),
            mapping_or_empty(getattr(snapshot, 'coordination', {})),
            heartbeats,
            paths=getattr(snapshot, 'paths', None),
            task_executions=object_record_map(getattr(snapshot, 'task_executions', {})),
        ),
        paths=getattr(snapshot, 'paths', None),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _effective_coordination_task_ids(
    snapshot: object,
    agent_id: str,
    *,
    active_task_ids: List[str],
    extra_task_ids: object,
) -> List[str]:
    tokens = merge_list_tokens(
        _retained_coordination_task_ids(snapshot, agent_id, active_task_ids=active_task_ids),
        normalize_task_ids(extra_task_ids),
    )
    active_set = set(active_task_ids)
    task_ids = set(object_record_map(getattr(snapshot, 'tasks', {})).keys())
    return [task_id for task_id in tokens if task_id in task_ids and task_id not in active_set]


def _project_snapshot_heartbeats(
    agent_id: str,
    snapshot: object,
    *,
    coordination_task_ids: object,
    extra_context_refs: object,
) -> List[Dict[str, object]]:
    raw_heartbeats = mapping_sequence(getattr(snapshot, 'heartbeats', []))
    heartbeat_kwargs = project_agent_observation(
        agent_id,
        snapshot,
        coordination_task_ids=coordination_task_ids,
        extra_context_refs=extra_context_refs,
    )
    heartbeat_kwargs = _preserve_projected_active_presence(
        snapshot,
        agent_id,
        heartbeat_kwargs,
    )
    heartbeat_kwargs = _with_projected_progress(snapshot, agent_id, heartbeat_kwargs)
    projected: List[Dict[str, object]] = []
    replaced = False
    for raw_heartbeat in raw_heartbeats:
        heartbeat = dict(raw_heartbeat) if isinstance(raw_heartbeat, dict) else {}
        token = str(heartbeat.get('agent_id') or '').strip()
        if token != agent_id:
            projected.append(heartbeat)
            continue
        heartbeat.update(heartbeat_kwargs)
        heartbeat['agent_id'] = agent_id
        heartbeat['age_seconds'] = 0
        replaced = True
        projected.append(heartbeat)
    if replaced:
        return projected
    projected.append(
        {
            'agent_id': agent_id,
            'age_seconds': 0,
            **heartbeat_kwargs,
        }
    )
    return projected


def _preserve_projected_active_presence(
    snapshot: object,
    agent_id: str,
    heartbeat_kwargs: Dict[str, object],
) -> Dict[str, object]:
    active_task_ids = merge_list_tokens(heartbeat_kwargs.get('active_task_ids'))
    if active_task_ids:
        return heartbeat_kwargs
    existing_heartbeat = _agent_heartbeat(snapshot, agent_id)
    if not existing_heartbeat:
        return heartbeat_kwargs
    known_task_ids = set(object_record_map(getattr(snapshot, 'tasks', {})).keys())
    preserved_active_task_ids = [
        task_id
        for task_id in merge_list_tokens(existing_heartbeat.get('active_task_ids'))
        if task_id in known_task_ids
    ]
    if not preserved_active_task_ids:
        return heartbeat_kwargs
    tasks = object_record_map(getattr(snapshot, 'tasks', {}))
    payload = dict(heartbeat_kwargs)
    payload['active_task_ids'] = preserved_active_task_ids
    payload['active_subject_ids'] = merge_list_tokens(
        _subject_ids_for_tasks(tasks, preserved_active_task_ids),
        existing_heartbeat.get('active_subject_ids'),
    )
    payload['active_context_refs'] = merge_list_tokens(
        _context_refs_for_tasks(tasks, preserved_active_task_ids),
        normalize_context_refs(existing_heartbeat.get('active_context_refs')),
    )
    return payload


def _existing_agent_tokens(snapshot: object, agent_id: str, field: str) -> List[str]:
    heartbeat = _agent_heartbeat(snapshot, agent_id)
    if heartbeat:
        return merge_list_tokens(heartbeat.get(field))
    awareness = getattr(snapshot, 'awareness', {})
    agents = awareness.get('agents') if isinstance(awareness, dict) else {}
    agents = agents if isinstance(agents, dict) else {}
    agent_view = agents.get(agent_id)
    agent_view = agent_view if isinstance(agent_view, dict) else {}
    return merge_list_tokens(agent_view.get(field))


def _retained_coordination_task_ids(
    snapshot: object,
    agent_id: str,
    *,
    active_task_ids: List[str],
) -> List[str]:
    active_set = set(active_task_ids)
    retained: List[str] = []
    for task_id in _existing_agent_tokens(snapshot, agent_id, 'coordination_task_ids'):
        if task_id in active_set:
            continue
        if task_id not in object_record_map(getattr(snapshot, 'tasks', {})):
            continue
        if _task_requires_coordination(snapshot, agent_id, task_id):
            retained.append(task_id)
    return retained


def _retained_coordination_subject_ids(snapshot: object, agent_id: str) -> List[str]:
    retained: List[str] = []
    for subject_id in _existing_agent_tokens(snapshot, agent_id, 'coordination_subject_ids'):
        if _subject_requires_coordination(snapshot, agent_id, subject_id):
            retained.append(subject_id)
    return retained


def _retained_coordination_context_refs(snapshot: object, agent_id: str) -> List[str]:
    retained: List[str] = []
    for ref in _existing_agent_tokens(snapshot, agent_id, 'coordination_context_refs'):
        if _context_ref_requires_coordination(snapshot, agent_id, ref):
            retained.append(ref)
    return retained


def _task_requires_coordination(snapshot: object, agent_id: str, task_id: str) -> bool:
    report = _coordination_task_reports(snapshot).get(task_id)
    if not isinstance(report, dict):
        return True
    return bool(
        bool(report.get('handoff_ready'))
        or _report_has_handoff_followup(report)
        or _report_has_conflict(report)
        or merge_list_tokens(report.get('blocked_dependency_task_ids'))
        or _report_has_live_peer_scope(report, agent_id=agent_id)
        or _report_has_foreign_active_lease(report, agent_id=agent_id)
    )


def _existing_observed_marker(snapshot: object, agent_id: str) -> Dict[str, object]:
    """Return the current observed marker so a presence refresh never acknowledges unread events."""
    heartbeat = _agent_heartbeat(snapshot, agent_id)
    marker: Dict[str, object] = {}
    observed_event_id = str(heartbeat.get('observed_event_id') or '').strip()
    if observed_event_id:
        marker['observed_event_id'] = observed_event_id
    observed_ts = str(heartbeat.get('observed_ts') or '').strip()
    if observed_ts:
        marker['observed_ts'] = observed_ts
    return marker


def _preserve_existing_observation_focus(
    snapshot: object,
    agent_id: str,
    heartbeat_kwargs: Dict[str, object],
) -> Dict[str, object]:
    """Keep read-refresh from erasing the coordination focus established by observe."""
    heartbeat = _agent_heartbeat(snapshot, agent_id)
    if not heartbeat:
        return heartbeat_kwargs
    if not _existing_observed_marker(snapshot, agent_id):
        return heartbeat_kwargs
    payload = dict(heartbeat_kwargs)
    known_task_ids = set(getattr(snapshot, 'tasks', {}).keys())
    active_task_ids = set(merge_list_tokens(payload.get('active_task_ids') or []))
    existing_task_ids = [
        task_id
        for task_id in merge_list_tokens(heartbeat.get('coordination_task_ids') or [])
        if task_id in known_task_ids and task_id not in active_task_ids
    ]
    if existing_task_ids:
        payload['coordination_task_ids'] = merge_list_tokens(
            existing_task_ids,
            payload.get('coordination_task_ids') or [],
        )
    existing_subject_ids = merge_list_tokens(heartbeat.get('coordination_subject_ids') or [])
    if existing_subject_ids:
        payload['coordination_subject_ids'] = merge_list_tokens(
            existing_subject_ids,
            payload.get('coordination_subject_ids') or [],
        )
    existing_context_refs = normalize_context_refs(heartbeat.get('coordination_context_refs'))
    if existing_context_refs:
        payload['coordination_context_refs'] = merge_list_tokens(
            existing_context_refs,
            payload.get('coordination_context_refs') or [],
        )
    return payload


def _subject_requires_coordination(snapshot: object, agent_id: str, subject_id: str) -> bool:
    token = str(subject_id or '').strip()
    if not token:
        return False
    for report in _coordination_task_reports(snapshot).values():
        subject_ids = merge_list_tokens(report.get('subject_ids'))
        if token not in subject_ids:
            continue
        if _report_has_live_peer_scope(report, agent_id=agent_id):
            return True
        if _report_has_foreign_active_lease(report, agent_id=agent_id):
            return True
    return False


def _context_ref_requires_coordination(snapshot: object, agent_id: str, ref: str) -> bool:
    token = str(ref or '').strip()
    if not token:
        return False
    for report in _coordination_task_reports(snapshot).values():
        context_refs = normalize_context_refs(report.get('context_refs'))
        if token not in context_refs:
            continue
        if _report_has_live_peer_scope(report, agent_id=agent_id):
            return True
        if _report_has_foreign_active_lease(report, agent_id=agent_id):
            return True
    return False


def _report_has_live_peer_scope(report: Dict[str, object], *, agent_id: str) -> bool:
    observed_active_agent_ids = merge_list_tokens(report.get('observed_active_agent_ids'))
    observed_coordination_agent_ids = merge_list_tokens(
        report.get('observed_coordination_agent_ids')
    )
    for related_agent_id in observed_active_agent_ids + observed_coordination_agent_ids:
        if related_agent_id != agent_id:
            return True
    return False


def _report_has_foreign_active_lease(report: Dict[str, object], *, agent_id: str) -> bool:
    lease_agent_id = str(report.get('lease_agent_id') or '').strip()
    return bool(lease_agent_id) and lease_agent_id != agent_id


def _report_has_handoff_followup(report: Dict[str, object]) -> bool:
    last_activity = mapping_or_empty(report.get('last_activity'))
    execution_disposition = str(last_activity.get('execution_disposition') or '').strip()
    if execution_disposition == 'handoff':
        return True
    if str(last_activity.get('type') or '').strip() != 'lease.release':
        return False
    status = str(last_activity.get('status') or '').strip()
    return bool(status) and status != 'done'


def _report_has_conflict(report: Dict[str, object]) -> bool:
    return bool(
        merge_list_tokens(report.get('foreign_active_overlap_task_ids'))
        or merge_list_tokens(report.get('checkout_conflict_task_ids'))
        or merge_list_tokens(report.get('foreign_active_shared_task_ids'))
    )
