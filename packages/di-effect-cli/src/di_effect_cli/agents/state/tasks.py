"""control-plane task state helpers.

Responsibility: Build control-plane task state from event history and compute summaries.
Usage: Call build_state() for task/notes, task_exists() for lookup, status_counts() for totals.
Boundary: Pure transformations over event data; no I/O beyond caller-provided events.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Tuple
from typing import cast

from di_effect_cli.agents.core.constants import STATUS_ORDER
from di_effect_cli.agents.io.files import normalize_files
from di_effect_cli.agents.state.events import load_events

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_state',
    'status_counts',
    'task_exists',
]

# ============================================================================
# Public API
# ============================================================================


def build_state(
    events: List[Dict],
) -> Tuple[Dict[str, Dict], List[Dict]]:
    """Build task state and notes from control-plane events.

    Args:
        events (List[Dict]): Event records to process.

    Returns:
        Tuple[Dict[str, Dict], List[Dict]]: Tasks mapping and notes list.
    """
    tasks: Dict[str, Dict] = {}
    notes: List[Dict] = []
    for event in events:
        payload = event.get('payload')
        payload_dict = payload if isinstance(payload, dict) else {}
        event_type = event.get('type') or payload_dict.get('type')
        task_id = event.get('task_id') or payload_dict.get('task_id')
        if event_type in ('task.add', 'task.update', 'task.move'):
            if not task_id:
                continue
            _update_task(tasks, task_id, event)
            continue
        if event_type == 'claim':
            if not task_id:
                continue
            _update_task(tasks, task_id, event, force_status='now')
            continue
        if event_type == 'release':
            if not task_id:
                continue
            _update_task(tasks, task_id, event)
            continue
        if event_type == 'note':
            notes.append(event)
            continue
    return tasks, notes


def task_exists(task_id: str) -> bool:
    """Return True when the task exists in current control-plane state.

    Args:
        task_id (str): Task identifier to check.

    Returns:
        bool: True when the task is present.
    """
    tasks, _ = build_state(load_events())
    return task_id in tasks


def status_counts(tasks: Dict[str, Dict]) -> Dict[str, int]:
    """Return counts of tasks per control-plane status.

    Args:
        tasks (Dict[str, Dict]): Task mapping from build_state.

    Returns:
        Dict[str, int]: Status counts keyed by status.
    """
    counts = cast(Dict[str, int], dict.fromkeys(STATUS_ORDER, 0))
    for task in tasks.values():
        status = task.get('status') or 'next'
        if status not in counts:
            continue
        counts[status] += 1
    return counts


# ============================================================================
# Private Helpers
# ============================================================================


def _task_entry(task_id: str) -> Dict:
    return {
        'id': task_id,
        'title': 'UNDEFINED',
        'commit_type': '',
        'status': 'next',
        'scope': '',
        'goal': '',
        'acceptance': [],
        'risk_budget': '',
        'owner': '',
        'files': [],
        'reason': '',
        'priority': 0,
        'updated': None,
        'last_agent': None,
    }


def _apply_task_fields(task: Dict, event: Dict) -> None:  # noqa: C901
    if 'title' in event and event.get('title'):
        task['title'] = str(event['title'])
    if 'commit_type' in event:
        task['commit_type'] = str(event.get('commit_type') or '')
    if 'scope' in event:
        task['scope'] = str(event.get('scope') or '')
    if 'goal' in event:
        task['goal'] = str(event.get('goal') or '')
    if 'acceptance' in event:
        acceptance = event.get('acceptance')
        if isinstance(acceptance, list):
            task['acceptance'] = [str(item) for item in acceptance if str(item).strip()]
        elif isinstance(acceptance, str):
            task['acceptance'] = [acceptance] if acceptance.strip() else []
        else:
            task['acceptance'] = []
    if 'risk_budget' in event:
        task['risk_budget'] = str(event.get('risk_budget') or '')
    if 'owner' in event:
        task['owner'] = str(event.get('owner') or '')
    if 'files' in event:
        task['files'] = normalize_files(event.get('files'))
    if 'status' in event and event.get('status') in STATUS_ORDER:
        task['status'] = event['status']
    if 'reason' in event:
        task['reason'] = str(event.get('reason') or '')
    if 'priority' in event:
        try:
            task['priority'] = int(event.get('priority') or 0)
        except (TypeError, ValueError):
            task['priority'] = 0


def _update_task(
    tasks: Dict[str, Dict], task_id: str, event: Dict, *, force_status: str = ''
) -> None:
    task = tasks.get(task_id, _task_entry(task_id))
    _apply_task_fields(task, event)
    if force_status:
        task['status'] = force_status
    task['updated'] = event.get('ts')
    task['last_agent'] = event.get('agent')
    tasks[task_id] = task
