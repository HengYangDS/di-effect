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
from typing import cast

from di_effect_contracts.repo.event_rows import event_has
from di_effect_contracts.repo.event_rows import event_text
from di_effect_contracts.repo.event_rows import event_value
from di_effect_contracts.repo.task_kernel_metadata import normalize_task_kernel_metadata_patch
from di_effect_contracts.repo.task_kernel_metadata import normalize_task_kernel_metadata_snapshot
from di_effect_contracts.repo.transition_capsule import handoff_locator_fields_present
from di_effect_contracts.repo.transition_capsule import resolve_handoff_json_ref_fields
from di_effect_contracts.repo.transition_capsule import resolve_transition_capsule_snapshot
from di_effect_contracts.repo.transition_capsule import transition_capsule_has_handoff

from di_effect_cli.agents.core.constants import STATUS_ORDER
from di_effect_cli.agents.core.identity import normalize_context_refs
from di_effect_cli.agents.core.identity import normalize_task_ids
from di_effect_cli.agents.io.files import normalize_files
from di_effect_cli.agents.state.events import load_events
from di_effect_contracts.repo.event_rows import event_has
from di_effect_contracts.repo.event_rows import event_text
from di_effect_contracts.repo.event_rows import event_value
from di_effect_contracts.repo.task_kernel_metadata import normalize_task_kernel_metadata_patch
from di_effect_contracts.repo.task_kernel_metadata import normalize_task_kernel_metadata_snapshot
from di_effect_contracts.repo.transition_capsule import handoff_locator_fields_present
from di_effect_contracts.repo.transition_capsule import resolve_handoff_json_ref_fields
from di_effect_contracts.repo.transition_capsule import resolve_transition_capsule_snapshot
from di_effect_contracts.repo.transition_capsule import transition_capsule_has_handoff

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_state',
    'status_counts',
    'task_dependency_entries',
    'task_exists',
    'unresolved_dependency_entries',
]

# ============================================================================
# Public API
# ============================================================================


def build_state(  # noqa: C901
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
        event_type = event_text(event, 'type')
        task_id = event_text(event, 'task_id')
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
        if event_type == 'task.handoff':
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
    counts = cast(Dict[str, int], dict.fromkeys(STATUS_ORDER, 0))
    for task in tasks.values():
        status = task.get('status') or 'next'
        if status not in counts:
            continue
        counts[status] += 1
    return counts


def task_dependency_entries(task: Dict, tasks: Dict[str, Dict]) -> List[Dict[str, object]]:
    """Return resolved dependency entries for one task.

    Args:
        task (Dict): Task mapping to inspect.
        tasks (Dict[str, Dict]): Full task mapping used to resolve dependency status.

    Returns:
        List[Dict[str, object]]: Dependency entries with task id, status, and resolution flag.
    """
    entries: List[Dict[str, object]] = []
    for dependency_id in normalize_task_ids(task.get('depends_on_task_ids')):
        dependency_task = tasks.get(dependency_id) or {}
        dependency_status = str(dependency_task.get('status') or 'missing').strip() or 'missing'
        entries.append(
            {
                'task_id': dependency_id,
                'status': dependency_status,
                'resolved': dependency_status == 'done',
            }
        )
    return entries


def unresolved_dependency_entries(task: Dict, tasks: Dict[str, Dict]) -> List[Dict[str, object]]:
    """Return unresolved dependency entries for one task.

    Args:
        task (Dict): Task mapping to inspect.
        tasks (Dict[str, Dict]): Full task mapping used to resolve dependency status.

    Returns:
        List[Dict[str, object]]: Dependency entries that are not yet resolved.
    """
    return [entry for entry in task_dependency_entries(task, tasks) if not entry['resolved']]


# ============================================================================
# Private Helpers
# ============================================================================


def _task_entry(task_id: str) -> Dict:
    return {
        'id': task_id,
        'title': 'UNDEFINED',
        'commit_type': '',
        'task_branch': '',
        'status': 'next',
        'scope': '',
        'goal': '',
        'acceptance': [],
        'risk_budget': '',
        'responsible_agent_id': '',
        **normalize_task_kernel_metadata_snapshot({}),
        'depends_on_task_ids': [],
        'context_refs': [],
        'files': [],
        'shared_files': [],
        'shared_file_owner_task_id': '',
        'commit_cadence_minutes': 0,
        'reason': '',
        'priority': 0,
        'handoff_json_ref': '',
        'transition_capsule': {},
        'updated': None,
        'last_commit_ts': None,
        'last_push_ts': None,
        'last_agent': None,
    }


def _apply_task_fields(task: Dict, event: Dict) -> None:  # noqa: C901, PLR0912
    if event_has(event, 'title') and event_text(event, 'title'):
        task['title'] = event_text(event, 'title')
    if event_has(event, 'commit_type'):
        task['commit_type'] = event_text(event, 'commit_type')
    if event_has(event, 'task_branch'):
        task['task_branch'] = event_text(event, 'task_branch')
    if event_has(event, 'scope'):
        task['scope'] = event_text(event, 'scope')
    if event_has(event, 'goal'):
        task['goal'] = event_text(event, 'goal')
    if event_has(event, 'acceptance'):
        acceptance = event_value(event, 'acceptance')
        if isinstance(acceptance, list):
            task['acceptance'] = [str(item) for item in acceptance if str(item).strip()]
        elif isinstance(acceptance, str):
            task['acceptance'] = [acceptance] if acceptance.strip() else []
        else:
            task['acceptance'] = []
    if event_has(event, 'risk_budget'):
        task['risk_budget'] = event_text(event, 'risk_budget')
    if event_has(event, 'responsible_agent_id'):
        task['responsible_agent_id'] = event_text(event, 'responsible_agent_id')
    elif event_has(event, 'owner'):
        # Compatibility read for legacy events recorded before responsible_agent_id.
        task['responsible_agent_id'] = event_text(event, 'owner')
    _apply_kernel_compaction_fields(task, event)
    if event_has(event, 'depends_on_task_ids'):
        task['depends_on_task_ids'] = normalize_task_ids(event_value(event, 'depends_on_task_ids'))
    elif event_has(event, 'depends_on'):
        task['depends_on_task_ids'] = normalize_task_ids(event_value(event, 'depends_on'))
    if event_has(event, 'context_refs'):
        task['context_refs'] = normalize_context_refs(event_value(event, 'context_refs'))
    elif event_has(event, 'context_ref'):
        task['context_refs'] = normalize_context_refs(event_value(event, 'context_ref'))
    if event_has(event, 'files'):
        task['files'] = normalize_files(event_value(event, 'files'))
    if event_has(event, 'shared_files'):
        task['shared_files'] = normalize_files(event_value(event, 'shared_files'))
    if event_has(event, 'shared_file_owner_task_id'):
        task['shared_file_owner_task_id'] = event_text(event, 'shared_file_owner_task_id')
    if event_has(event, 'commit_cadence_minutes'):
        task['commit_cadence_minutes'] = _event_int(event, 'commit_cadence_minutes')
    if event_has(event, 'status') and event_text(event, 'status') in STATUS_ORDER:
        task['status'] = event_text(event, 'status')
    if event_has(event, 'reason'):
        task['reason'] = event_text(event, 'reason')
    if event_has(event, 'priority'):
        task['priority'] = _event_int(event, 'priority')
    handoff_json_ref = resolve_handoff_json_ref_fields(event)
    if handoff_locator_fields_present(event):
        task['handoff_json_ref'] = handoff_json_ref
    if _event_has_handoff_continuity(event):
        task['transition_capsule'] = resolve_transition_capsule_snapshot(event)


def _update_task(
    tasks: Dict[str, Dict], task_id: str, event: Dict, *, force_status: str = ''
) -> None:
    task = tasks.get(task_id, _task_entry(task_id))
    _apply_task_fields(task, event)
    if force_status:
        task['status'] = force_status
    task['updated'] = event_text(event, 'ts') or None
    task['last_agent'] = event_text(event, 'agent') or None
    tasks[task_id] = task


def _event_has_handoff_continuity(event: Dict) -> bool:
    """Return whether one event carries task-handoff continuity fields."""
    return event_has(event, 'transition_capsule') or transition_capsule_has_handoff(event)


def _update_task_note(tasks: Dict[str, Dict], task_id: str, event: Dict) -> None:
    task = tasks.get(task_id, _task_entry(task_id))
    message = event_text(event, 'message').strip().lower()
    if message.startswith('commit '):
        task['last_commit_ts'] = event_text(event, 'ts') or None
    if message.startswith('push '):
        task['last_push_ts'] = event_text(event, 'ts') or None
    tasks[task_id] = task


def _event_int(event: Dict, key: str) -> int:
    value = event_value(event, key)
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


def _apply_kernel_compaction_fields(task: Dict, event: Dict) -> None:
    """Apply compaction-aware kernel metadata from one task event."""
    task.update(normalize_task_kernel_metadata_patch(event))
