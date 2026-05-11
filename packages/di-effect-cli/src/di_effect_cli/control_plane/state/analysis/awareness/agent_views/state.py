"""State-derived inbox items for coordination-awareness agent views."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_cli.control_plane.core.text import preview_tokens
from di_effect_cli.control_plane.state.analysis.awareness.primitives import _preview_text
from di_effect_cli.control_plane.state.analysis.awareness.primitives import _report_peer_agent_ids
from di_effect_cli.control_plane.state.analysis.awareness.primitives import _task_has_conflict
from di_effect_core.normalize.tokens.sequences.text import collect_text_tokens
from di_effect_core.normalize.tokens.text import text_token

# ============================================================================
# Private Helpers
# ============================================================================


def _related_lease_or_owner(task_reports: Dict[str, Dict[str, Any]], task_id: str) -> str:
    report = task_reports.get(task_id) or {}
    return text_token(report.get('lease_agent_id') or report.get('responsible_agent_id'))


def _first_related_agent(task_reports: Dict[str, Dict[str, Any]], task_ids: Iterable[str]) -> str:
    for task_id in task_ids:
        token = _related_lease_or_owner(task_reports, text_token(task_id))
        if token:
            return token
    return ''


def _state_items(
    *,
    agent_id: str,
    primary_task_ids: List[str],
    task_reports: Dict[str, Dict[str, Any]],
) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for task_id in primary_task_ids:
        report = task_reports.get(task_id) or {}
        _append_item(items, _handoff_state_item(task_id, report, agent_id=agent_id))
        _append_item(items, _closeout_state_item(task_id, report, agent_id=agent_id))
        _append_item(items, _break_glass_state_item(task_id, report, agent_id=agent_id))
        _append_item(items, _ownership_state_item(task_id, report, agent_id=agent_id))
        items.extend(_dependency_state_items(task_id, report, task_reports))
        _append_item(items, _conflict_state_item(task_id, report, task_reports))
    return items


def _append_item(items: List[Dict[str, Any]], item: Optional[Dict[str, Any]]) -> None:
    """Append one optional awareness item when present."""
    if item:
        items.append(item)


def _handoff_state_item(
    task_id: str,
    report: Dict[str, Any],
    *,
    agent_id: str,
) -> Optional[Dict[str, Any]]:
    """Return one handoff-awareness item when the task is handoff-ready."""
    if not bool(report.get('handoff_ready')):
        return None
    summary = f'Task {task_id} has a handoff capsule ready'
    next_action = text_token(report.get('next_action'))
    if next_action:
        summary = f'{summary}: {_preview_text(next_action)}'
    return {
        'kind': 'handoff',
        'severity': 'action',
        'task_id': task_id,
        'related_agent_id': _handoff_related_agent_id(report, agent_id=agent_id),
        'ts': _report_last_activity_ts(report),
        'summary': summary,
    }


def _closeout_state_item(
    task_id: str,
    report: Dict[str, Any],
    *,
    agent_id: str,
) -> Optional[Dict[str, Any]]:
    """Return one closeout-awareness item when the task still has gap fields."""
    closeout_gap_fields = list(report.get('closeout_gap_fields') or [])
    if not closeout_gap_fields:
        return None
    summary = 'Task {} still needs closeout fields: {}'.format(
        task_id,
        preview_tokens(closeout_gap_fields, overflow='ellipsis'),
    )
    next_action = text_token(report.get('next_action'))
    if next_action:
        summary = f'{summary}. Next: {_preview_text(next_action)}'
    return {
        'kind': 'closeout',
        'severity': 'action',
        'task_id': task_id,
        'related_agent_id': _handoff_related_agent_id(report, agent_id=agent_id),
        'ts': _report_last_activity_ts(report),
        'summary': summary,
    }


def _break_glass_state_item(
    task_id: str,
    report: Dict[str, Any],
    *,
    agent_id: str,
) -> Optional[Dict[str, Any]]:
    """Return one break-glass-awareness item when the task lease was forced."""
    if not bool(report.get('lease_forced')):
        return None
    lease_agent_id = text_token(report.get('lease_agent_id'))
    reasons = collect_text_tokens(list(report.get('lease_force_override_reasons') or []))
    force_note = text_token(report.get('lease_force_note'))
    summary = f'Task {task_id} is active under break-glass'
    if reasons:
        summary = f'{summary}: {preview_tokens(reasons, overflow="ellipsis")}'
    if force_note:
        summary = f'{summary}. Note: {_preview_text(force_note)}'
    return {
        'kind': 'break-glass',
        'severity': 'warning',
        'task_id': task_id,
        'related_agent_id': lease_agent_id if lease_agent_id and lease_agent_id != agent_id else '',
        'ts': _report_last_activity_ts(report),
        'summary': summary,
    }


def _ownership_state_item(
    task_id: str,
    report: Dict[str, Any],
    *,
    agent_id: str,
) -> Optional[Dict[str, Any]]:
    """Return one ownership-awareness item when another agent holds the lease."""
    lease_agent_id = text_token(report.get('lease_agent_id'))
    if not lease_agent_id or lease_agent_id == agent_id:
        return None
    return {
        'kind': 'ownership',
        'severity': 'warning',
        'task_id': task_id,
        'related_agent_id': lease_agent_id,
        'ts': '',
        'summary': f'Task {task_id} is currently leased by {lease_agent_id}',
    }


def _dependency_state_items(
    task_id: str,
    report: Dict[str, Any],
    task_reports: Dict[str, Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Return dependency-awareness items for one task."""
    return [
        {
            'kind': 'dependency',
            'severity': 'warning',
            'task_id': task_id,
            'related_task_ids': [dependency_id],
            'related_agent_id': _related_lease_or_owner(task_reports, dependency_id),
            'ts': '',
            'summary': f'Task {task_id} is waiting on dependency {dependency_id}',
        }
        for dependency_id in list(report.get('blocked_dependency_task_ids') or [])
    ]


def _conflict_state_item(
    task_id: str,
    report: Dict[str, Any],
    task_reports: Dict[str, Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    """Return one conflict-awareness item when coordination work is needed."""
    if not _task_has_conflict(report):
        return None
    conflict_targets = collect_text_tokens(
        list(report.get('foreign_active_overlap_task_ids') or []),
        list(report.get('checkout_conflict_task_ids') or []),
        list(report.get('foreign_active_shared_task_ids') or []),
    )
    return {
        'kind': 'conflict',
        'severity': 'action',
        'task_id': task_id,
        'related_task_ids': conflict_targets,
        'related_agent_id': _first_related_agent(task_reports, conflict_targets),
        'ts': '',
        'summary': 'Task {} needs coordination with {}'.format(
            task_id,
            preview_tokens(conflict_targets, overflow='ellipsis') or 'parallel work',
        ),
    }


def _report_last_activity_ts(report: Dict[str, Any]) -> str:
    """Return one report's last-activity timestamp token."""
    return text_token((report.get('last_activity') or {}).get('ts'))


def _handoff_related_agent_id(report: Dict[str, Any], *, agent_id: str) -> str:
    peer_agent_ids = _report_peer_agent_ids(report, agent_id=agent_id)
    if peer_agent_ids:
        return peer_agent_ids[0]
    return text_token(report.get('lease_agent_id'))
