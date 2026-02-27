"""ACP-2 task state helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Tuple

from scripts.agents.core.constants import STATUS_ORDER
from scripts.agents.core.events import _load_events
from scripts.agents.core.files import _normalize_files

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_state',
    '_status_counts',
    '_task_exists',
]

# ============================================================================
# Helpers
# ============================================================================


def _build_state(  # noqa: C901
    events: List[Dict],
) -> Tuple[Dict[str, Dict], List[Dict]]:
    tasks: Dict[str, Dict] = {}
    notes: List[Dict] = []
    for event in events:
        event_type = event.get('type')
        task_id = event.get('task_id')
        if event_type == 'task.add':
            if not task_id:
                continue
            task = tasks.get(task_id, _task_entry(task_id))
            _apply_task_fields(task, event)
            task['updated'] = event.get('ts')
            task['last_agent'] = event.get('agent')
            tasks[task_id] = task
            continue
        if event_type == 'task.update':
            if not task_id:
                continue
            task = tasks.get(task_id, _task_entry(task_id))
            _apply_task_fields(task, event)
            task['updated'] = event.get('ts')
            task['last_agent'] = event.get('agent')
            tasks[task_id] = task
            continue
        if event_type == 'task.move':
            if not task_id:
                continue
            task = tasks.get(task_id, _task_entry(task_id))
            _apply_task_fields(task, event)
            task['updated'] = event.get('ts')
            task['last_agent'] = event.get('agent')
            tasks[task_id] = task
            continue
        if event_type == 'claim':
            if not task_id:
                continue
            task = tasks.get(task_id, _task_entry(task_id))
            task['status'] = 'now'
            task['updated'] = event.get('ts')
            task['last_agent'] = event.get('agent')
            tasks[task_id] = task
            continue
        if event_type == 'release':
            if not task_id:
                continue
            task = tasks.get(task_id, _task_entry(task_id))
            if event.get('status') in STATUS_ORDER:
                task['status'] = event['status']
            task['updated'] = event.get('ts')
            task['last_agent'] = event.get('agent')
            tasks[task_id] = task
            continue
        if event_type == 'note':
            notes.append(event)
            continue
    return tasks, notes


def _task_exists(task_id: str) -> bool:
    tasks, _ = _build_state(_load_events())
    return task_id in tasks


def _status_counts(tasks: Dict[str, Dict]) -> Dict[str, int]:
    counts = dict.fromkeys(STATUS_ORDER, 0)
    for task in tasks.values():
        status = task.get('status') or 'next'
        if status not in counts:
            continue
        counts[status] += 1
    return counts


def _task_entry(task_id: str) -> Dict:
    return {
        'id': task_id,
        'title': 'UNDEFINED',
        'status': 'next',
        'scope': '',
        'files': [],
        'reason': '',
        'priority': 0,
        'updated': None,
        'last_agent': None,
    }


def _apply_task_fields(task: Dict, event: Dict) -> None:
    if 'title' in event and event.get('title'):
        task['title'] = str(event['title'])
    if 'scope' in event:
        task['scope'] = str(event.get('scope') or '')
    if 'files' in event:
        task['files'] = _normalize_files(event.get('files'))
    if 'status' in event and event.get('status') in STATUS_ORDER:
        task['status'] = event['status']
    if 'reason' in event:
        task['reason'] = str(event.get('reason') or '')
    if 'priority' in event:
        try:
            task['priority'] = int(event.get('priority') or 0)
        except (TypeError, ValueError):
            task['priority'] = 0
