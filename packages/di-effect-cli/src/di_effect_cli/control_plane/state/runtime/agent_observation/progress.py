"""Progress projection for agent observation heartbeats."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.control_plane.core.identity import normalize_task_ids
from di_effect_cli.control_plane.payload.coercion import object_record_map
from di_effect_core.normalize.tokens.sequences.lists import merge_list_tokens

from .snapshot import _agent_heartbeat
from .snapshot import _coordination_task_reports

# ============================================================================
# Private Helpers
# ============================================================================


def _with_projected_progress(
    snapshot: object,
    agent_id: str,
    heartbeat_kwargs: Dict[str, object],
    *,
    explicit_progress: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    payload = dict(heartbeat_kwargs)
    active_task_ids = merge_list_tokens(payload.get('active_task_ids'))
    active_set = set(active_task_ids)
    coordination_task_ids = [
        task_id
        for task_id in merge_list_tokens(payload.get('coordination_task_ids'))
        if task_id not in active_set
    ]
    progress_payload = _project_agent_progress(
        snapshot,
        agent_id=agent_id,
        active_task_ids=active_task_ids,
        coordination_task_ids=coordination_task_ids,
    )
    progress_payload = _preserve_existing_explicit_progress(
        snapshot,
        agent_id=agent_id,
        heartbeat_kwargs=payload,
        progress_payload=progress_payload,
    )
    progress_payload = _overlay_explicit_progress(progress_payload, explicit_progress)
    payload.update(progress_payload)
    return payload


def _preserve_existing_explicit_progress(
    snapshot: object,
    *,
    agent_id: str,
    heartbeat_kwargs: Dict[str, object],
    progress_payload: Dict[str, object],
) -> Dict[str, object]:
    existing_heartbeat = _agent_heartbeat(snapshot, agent_id)
    if not existing_heartbeat or not progress_payload:
        return progress_payload
    if not _progress_scope_matches(existing_heartbeat, heartbeat_kwargs):
        return progress_payload
    payload = dict(progress_payload)
    existing_progress = _existing_progress_payload(existing_heartbeat)
    payload.update(existing_progress)
    return payload


def _existing_progress_payload(heartbeat: Dict[str, object]) -> Dict[str, object]:
    payload: Dict[str, object] = {}
    for key in ('progress_phase', 'progress_summary', 'progress_next_step'):
        token = str(heartbeat.get(key) or '').strip()
        if token:
            payload[key] = token
    for key in ('progress_blockers', 'progress_owned_paths', 'progress_evidence_refs'):
        values = merge_list_tokens(heartbeat.get(key))
        if values:
            payload[key] = values
    return payload


def _overlay_explicit_progress(
    progress_payload: Dict[str, object],
    explicit_progress: Optional[Dict[str, object]],
) -> Dict[str, object]:
    payload = dict(progress_payload)
    explicit = explicit_progress if isinstance(explicit_progress, dict) else {}
    if not explicit:
        return payload
    progress_phase = str(explicit.get('progress_phase') or '').strip()
    progress_summary = str(explicit.get('progress_summary') or '').strip()
    progress_next_step = str(explicit.get('progress_next_step') or '').strip()
    progress_blockers = merge_list_tokens(explicit.get('progress_blockers'))
    progress_owned_paths = merge_list_tokens(explicit.get('progress_owned_paths'))
    progress_evidence_refs = merge_list_tokens(explicit.get('progress_evidence_refs'))
    if progress_phase:
        payload['progress_phase'] = progress_phase
    if progress_summary:
        payload['progress_summary'] = progress_summary
    if progress_next_step:
        payload['progress_next_step'] = progress_next_step
    if progress_blockers:
        payload['progress_blockers'] = progress_blockers
    if progress_owned_paths:
        payload['progress_owned_paths'] = progress_owned_paths
    if progress_evidence_refs:
        payload['progress_evidence_refs'] = progress_evidence_refs
    return payload


def _progress_scope_matches(
    existing_heartbeat: Dict[str, object],
    heartbeat_kwargs: Dict[str, object],
) -> bool:
    current_active_task_ids = merge_list_tokens(heartbeat_kwargs.get('active_task_ids'))
    existing_active_task_ids = merge_list_tokens(existing_heartbeat.get('active_task_ids'))
    if current_active_task_ids != existing_active_task_ids:
        return False
    current_active_set = set(current_active_task_ids)
    existing_active_set = set(existing_active_task_ids)
    current_coordination_task_ids = [
        task_id
        for task_id in merge_list_tokens(heartbeat_kwargs.get('coordination_task_ids'))
        if task_id not in current_active_set
    ]
    existing_coordination_task_ids = [
        task_id
        for task_id in merge_list_tokens(existing_heartbeat.get('coordination_task_ids'))
        if task_id not in existing_active_set
    ]
    return current_coordination_task_ids == existing_coordination_task_ids


def _project_agent_progress(
    snapshot: object,
    *,
    agent_id: str,
    active_task_ids: List[str],
    coordination_task_ids: List[str],
) -> Dict[str, object]:
    tasks = object_record_map(getattr(snapshot, 'tasks', {}))
    task_reports = _coordination_task_reports(snapshot)
    if active_task_ids:
        phase = _active_progress_phase(
            task_reports, active_task_ids=active_task_ids, agent_id=agent_id
        )
        primary_task_id = _primary_progress_task_id(
            task_reports,
            task_ids=active_task_ids,
            phase=phase,
            agent_id=agent_id,
        )
        next_step = _task_progress_next_step(
            task_reports.get(primary_task_id) or {},
            task_id=primary_task_id,
            phase=phase,
            agent_id=agent_id,
        )
        blockers = _progress_blockers_for_task_ids(
            task_reports,
            task_ids=active_task_ids,
            agent_id=agent_id,
            include_closeout=phase == 'closeout',
        )
        active_payload: Dict[str, object] = {
            'progress_phase': phase,
            'progress_summary': _progress_summary(
                tasks,
                task_ids=active_task_ids,
                action_label=_phase_action_label(phase),
            ),
        }
        if next_step:
            active_payload['progress_next_step'] = next_step
        if blockers:
            active_payload['progress_blockers'] = blockers
        owned_paths = _path_refs_for_tasks(tasks, active_task_ids)
        if owned_paths:
            active_payload['progress_owned_paths'] = owned_paths
        evidence_refs = _progress_evidence_refs(task_reports, active_task_ids=active_task_ids)
        if evidence_refs:
            active_payload['progress_evidence_refs'] = evidence_refs
        return active_payload
    if coordination_task_ids:
        primary_task_id = _primary_progress_task_id(
            task_reports,
            task_ids=coordination_task_ids,
            phase='coordinating',
            agent_id=agent_id,
        )
        next_step = _task_progress_next_step(
            task_reports.get(primary_task_id) or {},
            task_id=primary_task_id,
            phase='coordinating',
            agent_id=agent_id,
        )
        blockers = _progress_blockers_for_task_ids(
            task_reports,
            task_ids=coordination_task_ids,
            agent_id=agent_id,
            include_closeout=False,
        )
        coordination_payload: Dict[str, object] = {
            'progress_phase': 'coordinating',
            'progress_summary': _progress_summary(
                tasks,
                task_ids=coordination_task_ids,
                action_label='Coordinating on',
            ),
        }
        if next_step:
            coordination_payload['progress_next_step'] = next_step
        if blockers:
            coordination_payload['progress_blockers'] = blockers
        evidence_refs = _progress_evidence_refs(task_reports, active_task_ids=coordination_task_ids)
        if evidence_refs:
            coordination_payload['progress_evidence_refs'] = evidence_refs
        return coordination_payload
    return {
        'progress_phase': 'idle',
        'progress_summary': 'Idle; no active or coordination tasks recorded.',
    }


def _active_progress_phase(
    task_reports: Dict[str, Dict[str, object]],
    *,
    active_task_ids: List[str],
    agent_id: str,
) -> str:
    if _progress_blockers_for_task_ids(
        task_reports,
        task_ids=active_task_ids,
        agent_id=agent_id,
        include_closeout=False,
    ):
        return 'blocked'
    if any(
        bool((task_reports.get(task_id) or {}).get('handoff_ready')) for task_id in active_task_ids
    ):
        return 'handoff'
    if any(
        merge_list_tokens((task_reports.get(task_id) or {}).get('closeout_gap_fields'))
        for task_id in active_task_ids
    ):
        return 'closeout'
    return 'executing'


def _primary_progress_task_id(
    task_reports: Dict[str, Dict[str, object]],
    *,
    task_ids: List[str],
    phase: str,
    agent_id: str,
) -> str:
    if phase == 'blocked':
        for task_id in task_ids:
            if _task_progress_blockers(
                task_reports.get(task_id) or {},
                task_id=task_id,
                agent_id=agent_id,
                include_closeout=False,
            ):
                return task_id
    if phase == 'handoff':
        for task_id in task_ids:
            if bool((task_reports.get(task_id) or {}).get('handoff_ready')):
                return task_id
    if phase == 'closeout':
        for task_id in task_ids:
            if merge_list_tokens((task_reports.get(task_id) or {}).get('closeout_gap_fields')):
                return task_id
    return task_ids[0] if task_ids else ''


def _progress_summary(
    tasks: Dict[str, Dict[str, object]],
    *,
    task_ids: List[str],
    action_label: str,
) -> str:
    if not task_ids:
        return 'Idle; no active or coordination tasks recorded.'
    labels = [_task_progress_label(tasks, task_id) for task_id in task_ids]
    if len(labels) == 1:
        return f'{action_label} {labels[0]}.'
    preview = ', '.join(labels[:2])
    remaining = len(labels) - 2
    if remaining > 0:
        preview = f'{preview}, +{remaining} more'
    return f'{action_label} {len(labels)} tasks: {preview}.'


def _phase_action_label(phase: str) -> str:
    if phase == 'blocked':
        return 'Blocked on'
    if phase == 'handoff':
        return 'Preparing handoff for'
    if phase == 'closeout':
        return 'Closing out'
    return 'Executing'


def _task_progress_label(tasks: Dict[str, Dict[str, object]], task_id: str) -> str:
    task = tasks.get(task_id) or {}
    title = str(task.get('title') or '').strip()
    if title:
        return f'{task_id} ({title})'
    return task_id


def _task_progress_next_step(
    report: Dict[str, object],
    *,
    task_id: str,
    phase: str,
    agent_id: str,
) -> str:
    next_action = str(report.get('next_action') or '').strip()
    if next_action:
        return next_action
    if phase == 'blocked':
        return _blocked_progress_next_step(report, task_id=task_id, agent_id=agent_id)
    if phase == 'coordinating':
        return _coordination_progress_next_step(report, task_id=task_id, agent_id=agent_id)
    if phase == 'handoff':
        return f'Complete the handoff capsule for {task_id}.'
    if phase == 'closeout':
        return f'Close remaining handoff gaps for {task_id}.'
    if task_id:
        return f'Advance {task_id} and publish the next repo-visible state change.'
    return ''


def _blocked_progress_next_step(
    report: Dict[str, object],
    *,
    task_id: str,
    agent_id: str,
) -> str:
    dependency_ids = normalize_task_ids(report.get('blocked_dependency_task_ids'))
    if dependency_ids:
        return 'Wait for dependency {} before continuing {}.'.format(
            ', '.join(dependency_ids[:2]),
            task_id,
        )
    overlap_ids = normalize_task_ids(report.get('foreign_active_overlap_task_ids'))
    if overlap_ids:
        return 'Resolve overlapping scope with {} before editing {}.'.format(
            ', '.join(overlap_ids[:2]),
            task_id,
        )
    shared_ids = normalize_task_ids(report.get('foreign_active_shared_task_ids'))
    if shared_ids:
        return 'Resolve shared-scope coordination with {} before editing {}.'.format(
            ', '.join(shared_ids[:2]),
            task_id,
        )
    checkout_ids = normalize_task_ids(report.get('checkout_conflict_task_ids'))
    if checkout_ids:
        return 'Resolve checkout conflict with {} before continuing {}.'.format(
            ', '.join(checkout_ids[:2]),
            task_id,
        )
    lease_agent_id = str(report.get('lease_agent_id') or '').strip()
    if lease_agent_id and lease_agent_id != agent_id:
        return f'Coordinate with {lease_agent_id} before continuing {task_id}.'
    return ''


def _coordination_progress_next_step(
    report: Dict[str, object],
    *,
    task_id: str,
    agent_id: str,
) -> str:
    blockers = _task_progress_blockers(
        report,
        task_id=task_id,
        agent_id=agent_id,
        include_closeout=False,
    )
    if blockers:
        return blockers[0]
    return f'Observe and sync on {task_id}.'


def _progress_blockers_for_task_ids(
    task_reports: Dict[str, Dict[str, object]],
    *,
    task_ids: List[str],
    agent_id: str,
    include_closeout: bool,
) -> List[str]:
    blockers: List[str] = []
    for task_id in task_ids:
        blockers = merge_list_tokens(
            blockers,
            _task_progress_blockers(
                task_reports.get(task_id) or {},
                task_id=task_id,
                agent_id=agent_id,
                include_closeout=include_closeout,
            ),
        )
    return blockers


def _task_progress_blockers(
    report: Dict[str, object],
    *,
    task_id: str,
    agent_id: str,
    include_closeout: bool,
) -> List[str]:
    blockers: List[str] = []
    dependency_ids = normalize_task_ids(report.get('blocked_dependency_task_ids'))
    if dependency_ids:
        blockers.append(f'{task_id}: waiting on dependency {", ".join(dependency_ids[:2])}')
    overlap_ids = normalize_task_ids(report.get('foreign_active_overlap_task_ids'))
    if overlap_ids:
        blockers.append(f'{task_id}: overlapping scope with {", ".join(overlap_ids[:2])}')
    shared_ids = normalize_task_ids(report.get('foreign_active_shared_task_ids'))
    if shared_ids:
        blockers.append(f'{task_id}: shared-file coordination with {", ".join(shared_ids[:2])}')
    checkout_ids = normalize_task_ids(report.get('checkout_conflict_task_ids'))
    if checkout_ids:
        blockers.append(f'{task_id}: checkout conflict with {", ".join(checkout_ids[:2])}')
    lease_agent_id = str(report.get('lease_agent_id') or '').strip()
    if lease_agent_id and lease_agent_id != agent_id:
        blockers.append(f'{task_id}: lease held by {lease_agent_id}')
    if include_closeout:
        closeout_gap_fields = merge_list_tokens(report.get('closeout_gap_fields'))
        if closeout_gap_fields:
            blockers.append(
                f'{task_id}: missing closeout fields {", ".join(closeout_gap_fields[:3])}'
            )
    return blockers


def _path_refs_for_tasks(tasks: Dict[str, Dict[str, object]], task_ids: List[str]) -> List[str]:
    path_refs: List[str] = []
    for task_id in task_ids:
        task = tasks.get(task_id) or {}
        path_refs = merge_list_tokens(
            path_refs,
            merge_list_tokens(task.get('files'), task.get('shared_files')),
        )
    return path_refs


def _progress_evidence_refs(
    task_reports: Dict[str, Dict[str, object]],
    *,
    active_task_ids: List[str],
) -> List[str]:
    evidence_refs: List[str] = []
    for task_id in active_task_ids:
        handoff_json_ref = str(
            (task_reports.get(task_id) or {}).get('handoff_json_ref') or ''
        ).strip()
        if handoff_json_ref:
            evidence_refs = merge_list_tokens(evidence_refs, [handoff_json_ref])
    return evidence_refs
