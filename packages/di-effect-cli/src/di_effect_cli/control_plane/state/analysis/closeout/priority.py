"""Continuity-based closeout-priority helpers.

Responsibility: resolve closeout-first task ids from continuity truth instead of projection-only task reports.
Usage: imported by focus and lease flows that must close handoff residue before opening new work.
Boundary: read-only task selection across snapshot, awareness, and continuity state.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.control_plane.payload.coercion import object_dict
from di_effect_cli.control_plane.payload.coercion import object_list
from di_effect_cli.control_plane.payload.coercion import object_record_map
from di_effect_cli.control_plane.state.analysis.closeout.plan import resolve_task_closeout_plan
from di_effect_cli.control_plane.state.analysis.closeout.plan import (
    resolve_task_closeout_plan_sources,
)
from di_effect_core.normalize.tokens.sequences.lists import merge_list_tokens

# ============================================================================
# Types and Constants
# ============================================================================

_TAIL_CLOSE_PRIORITY_KIND_ORDER = {
    'break-glass': 0,
    'closeout-gap': 1,
}

# ============================================================================
# Public API
# ============================================================================


def agent_closeout_priority_task_ids(
    snapshot: Optional[object],
    *,
    awareness: Optional[Dict[str, object]],
    agent_id: str,
) -> List[str]:
    """Return one agent's closeout-gap task ids from continuity truth."""
    return [
        str(entry.get('task_id') or '').strip()
        for entry in agent_tail_close_priority_entries(
            snapshot,
            awareness=awareness,
            agent_id=agent_id,
        )
        if 'closeout-gap' in merge_list_tokens(entry.get('priority_kinds'))
        and str(entry.get('task_id') or '').strip()
    ]


def agent_tail_close_priority_entries(
    snapshot: Optional[object],
    *,
    awareness: Optional[Dict[str, object]],
    agent_id: str,
) -> List[Dict[str, object]]:
    """Return one agent's tail-close priority entries from continuity and active lease truth."""
    token = str(agent_id or '').strip()
    if snapshot is None or not token:
        return []
    paths = getattr(snapshot, 'paths', None)
    if paths is None:
        return []
    tasks = object_record_map(getattr(snapshot, 'tasks', {}))
    leases = object_record_map(getattr(snapshot, 'leases', {}))
    executions = object_record_map(getattr(snapshot, 'task_executions', {}))
    root = getattr(paths, 'root', None)
    root = root if isinstance(root, Path) else None
    handoffs_dir = getattr(paths, 'handoffs_dir', None)
    handoffs_dir = handoffs_dir if isinstance(handoffs_dir, Path) else None
    scoped_task_ids = merge_list_tokens(
        _awareness_scoped_task_ids(
            awareness if awareness is not None else getattr(snapshot, 'awareness', None),
            agent_id=token,
        ),
        _snapshot_scoped_task_ids(snapshot, agent_id=token),
    )
    entries: List[Dict[str, object]] = []
    for task_id in scoped_task_ids:
        task = tasks.get(task_id)
        if not isinstance(task, dict):
            continue
        lease = leases.get(task_id)
        lease = lease if isinstance(lease, dict) else {}
        execution = executions.get(task_id)
        execution = execution if isinstance(execution, dict) else {}
        closeout_plan = resolve_task_closeout_plan_sources(
            task,
            task_id=task_id,
            lease=lease,
            execution=execution,
            root=root,
            handoffs_dir=handoffs_dir,
            agent_id=token,
        )
        normalized_priority_kinds = _sorted_priority_kinds(closeout_plan.get('priority_kinds'))
        if not normalized_priority_kinds:
            continue
        entry = _tail_close_entry(
            task_id=task_id,
            closeout_plan=closeout_plan,
            lease=lease,
            priority_kinds=normalized_priority_kinds,
        )
        force_override_reasons = merge_list_tokens(lease.get('force_override_reasons'))
        if force_override_reasons:
            entry['force_override_reasons'] = force_override_reasons
        entries.append(entry)
    entries.sort(
        key=lambda entry: (
            min(
                (
                    _TAIL_CLOSE_PRIORITY_KIND_ORDER.get(kind, len(_TAIL_CLOSE_PRIORITY_KIND_ORDER))
                    for kind in merge_list_tokens(entry.get('priority_kinds'))
                ),
                default=len(_TAIL_CLOSE_PRIORITY_KIND_ORDER),
            ),
            str(entry.get('task_id') or '').strip(),
        )
    )
    return entries


def tail_close_debt_label(entries: List[Dict[str, object]]) -> str:
    """Return the shared label for one set of tail-close priority entries."""
    priority_kinds = {
        str(kind).strip()
        for entry in entries
        for kind in merge_list_tokens(entry.get('priority_kinds'))
        if str(kind).strip()
    }
    if priority_kinds == {'break-glass'}:
        return 'active break-glass debt'
    if priority_kinds == {'closeout-gap'}:
        return 'closeout debt'
    return 'tail-close debt'


def tail_close_entry_detail_text(
    entry: Optional[Dict[str, object]],
    *,
    snapshot: Optional[object] = None,
    agent_id: str = '',
    resolve_task_closeout_plan_fn: Optional[Callable[..., Dict[str, object]]] = None,
) -> str:
    """Return one actionable detail sentence block for one tail-close entry."""
    payload = entry if isinstance(entry, dict) else {}
    closeout_plan = object_dict(payload.get('closeout_plan'))
    if closeout_plan:
        return _tail_close_plan_detail_text(closeout_plan)
    token = str(payload.get('task_id') or '').strip()
    if snapshot is None or not token:
        return ''
    resolver = resolve_task_closeout_plan_fn or resolve_task_closeout_plan
    return _tail_close_plan_detail_text(resolver(snapshot, task_id=token, agent_id=agent_id))


# ============================================================================
# Private Helpers
# ============================================================================


def _awareness_scoped_task_ids(
    awareness: Optional[Dict[str, object]],
    *,
    agent_id: str,
) -> List[str]:
    if not isinstance(awareness, dict):
        return []
    agents = object_dict(awareness.get('agents'))
    raw_view = object_dict(agents.get(agent_id))
    return merge_list_tokens(
        raw_view.get('closeout_gap_task_ids'),
        raw_view.get('handoff_task_ids'),
        raw_view.get('coordination_task_ids'),
        raw_view.get('active_task_ids'),
        raw_view.get('responsible_task_ids'),
    )


def _snapshot_scoped_task_ids(
    snapshot: object,
    *,
    agent_id: str,
) -> List[str]:
    tasks = object_record_map(getattr(snapshot, 'tasks', {}))
    leases = object_record_map(getattr(snapshot, 'leases', {}))
    executions = object_record_map(getattr(snapshot, 'task_executions', {}))
    heartbeats = object_list(getattr(snapshot, 'heartbeats', []))
    return merge_list_tokens(
        [
            task_id
            for task_id, task in sorted(tasks.items())
            if isinstance(task, dict) and _task_responsible_agent_id(task) == agent_id
        ],
        [
            task_id
            for task_id, lease in sorted(leases.items())
            if isinstance(lease, dict)
            and str(lease.get('agent') or '').strip() == agent_id
            and not bool(lease.get('stale'))
        ],
        [
            task_id
            for task_id, execution in sorted(executions.items())
            if isinstance(execution, dict) and _execution_agent_id(execution) == agent_id
        ],
        _heartbeat_task_ids(heartbeats, agent_id=agent_id),
    )


def _task_responsible_agent_id(task: Dict[str, object]) -> str:
    return str(task.get('responsible_agent_id') or '').strip()


def _execution_agent_id(execution: Dict[str, object]) -> str:
    agent_id = str(execution.get('agent_id') or execution.get('actor_id') or '').strip()
    if agent_id:
        return agent_id
    transition_capsule = object_dict(execution.get('transition_capsule'))
    if not transition_capsule:
        return ''
    return str(transition_capsule.get('actor_id') or '').strip()


def _heartbeat_task_ids(
    heartbeats: List[object],
    *,
    agent_id: str,
) -> List[str]:
    scoped_task_ids: List[str] = []
    for raw_heartbeat in heartbeats:
        heartbeat = object_dict(raw_heartbeat)
        if str(heartbeat.get('agent_id') or '').strip() != agent_id:
            continue
        scoped_task_ids = merge_list_tokens(
            scoped_task_ids,
            heartbeat.get('active_task_ids'),
            heartbeat.get('coordination_task_ids'),
        )
    return scoped_task_ids


def _tail_close_entry(
    *,
    task_id: str,
    closeout_plan: Dict[str, object],
    lease: Dict[str, object],
    priority_kinds: List[str],
) -> Dict[str, object]:
    entry: Dict[str, object] = {
        'task_id': task_id,
        'priority_kinds': priority_kinds,
        'state': str(closeout_plan.get('state') or '').strip(),
        'label': str(closeout_plan.get('label') or '').strip(),
        'closeout_plan': closeout_plan,
    }
    break_glass_reasons = merge_list_tokens(closeout_plan.get('break_glass_reasons'))
    if break_glass_reasons:
        entry['break_glass_reasons'] = break_glass_reasons
    if not break_glass_reasons:
        break_glass_reasons = merge_list_tokens(lease.get('force_override_reasons'))
        if break_glass_reasons:
            entry['break_glass_reasons'] = break_glass_reasons
    return entry


def _tail_close_plan_detail_text(closeout_plan: Dict[str, object]) -> str:
    from di_effect_cli.control_plane.state.analysis.closeout.plan import closeout_plan_summary_text

    return closeout_plan_summary_text(closeout_plan, include_operator_hint=False)


def _sorted_priority_kinds(values: object) -> List[str]:
    kinds = merge_list_tokens(values)
    return sorted(
        kinds,
        key=lambda kind: (
            _TAIL_CLOSE_PRIORITY_KIND_ORDER.get(kind, len(_TAIL_CLOSE_PRIORITY_KIND_ORDER)),
            kind,
        ),
    )
