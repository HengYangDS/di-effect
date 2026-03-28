"""Control-plane task state helpers.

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
            if task_id:
                _update_task_note(tasks, task_id, event)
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
    counts = dict.fromkeys(STATUS_ORDER, 0)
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
        'responsible_agent_id': '',
        'files': [],
        'shared_files': [],
        'shared_file_owner_task_id': '',
        'commit_cadence_minutes': 0,
        'reason': '',
        'priority': 0,
        'updated': None,
        'last_commit_ts': None,
        'last_push_ts': None,
        'last_agent': None,
    }


def _apply_task_fields(task: Dict, event: Dict) -> None:  # noqa: C901, PLR0912
    if _event_has(event, 'title') and _event_field(event, 'title'):
        task['title'] = str(_event_field(event, 'title'))
    if _event_has(event, 'commit_type'):
        task['commit_type'] = str(_event_field(event, 'commit_type') or '')
    if _event_has(event, 'scope'):
        task['scope'] = str(_event_field(event, 'scope') or '')
    if _event_has(event, 'goal'):
        task['goal'] = str(_event_field(event, 'goal') or '')
    if _event_has(event, 'acceptance'):
        acceptance = _event_field(event, 'acceptance')
        if isinstance(acceptance, list):
            task['acceptance'] = [str(item) for item in acceptance if str(item).strip()]
        elif isinstance(acceptance, str):
            task['acceptance'] = [acceptance] if acceptance.strip() else []
        else:
            task['acceptance'] = []
    if _event_has(event, 'risk_budget'):
        task['risk_budget'] = str(_event_field(event, 'risk_budget') or '')
    if _event_has(event, 'responsible_agent_id'):
        task['responsible_agent_id'] = str(_event_field(event, 'responsible_agent_id') or '')
    elif _event_has(event, 'owner'):
        # Compatibility read for legacy events recorded before responsible_agent_id.
        task['responsible_agent_id'] = str(_event_field(event, 'owner') or '')
    if _event_has(event, 'files'):
        task['files'] = normalize_files(_event_field(event, 'files'))
    if _event_has(event, 'shared_files'):
        task['shared_files'] = normalize_files(_event_field(event, 'shared_files'))
    if _event_has(event, 'shared_file_owner_task_id'):
        task['shared_file_owner_task_id'] = str(
            _event_field(event, 'shared_file_owner_task_id') or ''
        )
    if _event_has(event, 'commit_cadence_minutes'):
        task['commit_cadence_minutes'] = _event_int(event, 'commit_cadence_minutes')
    if _event_has(event, 'status') and _event_field(event, 'status') in STATUS_ORDER:
        task['status'] = _event_field(event, 'status')
    if _event_has(event, 'reason'):
        task['reason'] = str(_event_field(event, 'reason') or '')
    if _event_has(event, 'priority'):
        task['priority'] = _event_int(event, 'priority')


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


def _update_task_note(tasks: Dict[str, Dict], task_id: str, event: Dict) -> None:
    task = tasks.get(task_id, _task_entry(task_id))
    message = str(_event_field(event, 'message') or '').strip().lower()
    if message.startswith('commit '):
        task['last_commit_ts'] = event.get('ts')
    if message.startswith('push '):
        task['last_push_ts'] = event.get('ts')
    tasks[task_id] = task


def _event_has(event: Dict, key: str) -> bool:
    payload = event.get('payload')
    return key in event or (isinstance(payload, dict) and key in payload)


def _event_field(event: Dict, key: str) -> object:
    payload = event.get('payload')
    if isinstance(payload, dict) and key in payload:
        return payload[key]
    return event.get(key)


def _event_int(event: Dict, key: str) -> int:
    value = _event_field(event, key)
    try:
        if value is None:
            return 0
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            return int(value)
        if isinstance(value, str):
            return int(value or 0)
        return int(str(value))
    except (TypeError, ValueError):
        return 0
