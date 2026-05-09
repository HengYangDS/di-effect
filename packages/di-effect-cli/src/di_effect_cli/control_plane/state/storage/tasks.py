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
from typing import Optional
from typing import Tuple

from di_effect_cli.control_plane.core.constants import STATUS_ORDER
from di_effect_cli.control_plane.core.identity import normalize_context_refs
from di_effect_cli.control_plane.core.identity import normalize_task_ids
from di_effect_cli.control_plane.io.files import normalize_files
from di_effect_cli.control_plane.state.storage.events import load_events
from di_effect_contracts.repo.events.lease import is_lease_acquire_event_type
from di_effect_contracts.repo.events.lease import is_lease_release_event_type
from di_effect_contracts.repo.events.rows import event_has
from di_effect_contracts.repo.events.rows import event_text
from di_effect_contracts.repo.events.rows import event_value
from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_patch
from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_snapshot
from di_effect_contracts.repo.tasks.acceptance import normalize_task_acceptance_rows
from di_effect_contracts.repo.transitions.capsule.normalization import (
    handoff_locator_fields_present,
)
from di_effect_contracts.repo.transitions.capsule.normalization import (
    resolve_handoff_json_ref_fields,
)
from di_effect_contracts.repo.transitions.capsule.normalization import (
    resolve_transition_capsule_snapshot,
)
from di_effect_contracts.repo.transitions.capsule.queries import transition_capsule_has_handoff
from di_effect_contracts.repo.transitions.contract.normalization import (
    normalize_transition_contract_rows,
)

# ============================================================================
# Types and Constants
# ============================================================================

_TASK_MUTATION_EVENT_TYPES = frozenset(
    {
        'task.add',
        'task.handoff',
        'task.move',
        'task.update',
    }
)
_TASK_TEXT_FIELDS: Tuple[Tuple[str, bool], ...] = (
    ('title', True),
    ('commit_type', False),
    ('task_branch', False),
    ('scope', False),
    ('goal', False),
    ('risk_budget', False),
    ('responsible_agent_id', False),
    ('shared_file_owner_task_id', False),
    ('reason', False),
)

# ============================================================================
# Public API
# ============================================================================


def build_state(
    events: List[Dict],
) -> Tuple[Dict[str, Dict], List[Dict]]:
    """Build task state and notes from control-plane events."""
    tasks: Dict[str, Dict] = {}
    notes: List[Dict] = []
    for event in events:
        _apply_state_event(tasks, notes, event)
    return tasks, notes


def task_exists(task_id: str) -> bool:
    """Return True when the task exists in current control-plane state."""
    tasks, _ = build_state(load_events())
    return task_id in tasks


def status_counts(tasks: Dict[str, Dict]) -> Dict[str, int]:
    """Return counts of tasks per control-plane status."""
    counts = dict.fromkeys(STATUS_ORDER, 0)
    for task in tasks.values():
        status = task.get('status') or 'next'
        if status not in counts:
            continue
        counts[status] += 1
    return counts


def task_dependency_entries(task: Dict, tasks: Dict[str, Dict]) -> List[Dict[str, object]]:
    """Return resolved dependency entries for one task."""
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
    """Return unresolved dependency entries for one task."""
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
        'transitions': [],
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


def _apply_state_event(tasks: Dict[str, Dict], notes: List[Dict], event: Dict) -> None:
    """Apply one event into task state and note projections."""
    event_type = event_text(event, 'type')
    task_id = event_text(event, 'task_id')
    if event_type == 'note':
        _append_note_event(tasks, notes, task_id, event)
        return
    force_status = _event_force_status(event_type)
    if force_status is None or not task_id:
        return
    _update_task(tasks, task_id, event, force_status=force_status)


def _append_note_event(
    tasks: Dict[str, Dict],
    notes: List[Dict],
    task_id: str,
    event: Dict,
) -> None:
    """Record one note event and update note-derived task timestamps."""
    notes.append(event)
    if task_id:
        _update_task_note(tasks, task_id, event)


def _event_force_status(event_type: str) -> Optional[str]:
    """Return a forced status override for one event type, when required."""
    if event_type in _TASK_MUTATION_EVENT_TYPES or is_lease_release_event_type(event_type):
        return ''
    if is_lease_acquire_event_type(event_type):
        return 'now'
    return None


def _apply_task_fields(task: Dict, event: Dict) -> None:
    _apply_text_fields(task, event)
    _apply_kernel_compaction_fields(task, event)
    _apply_acceptance_field(task, event)
    _apply_dependency_fields(task, event)
    _apply_context_ref_fields(task, event)
    _apply_file_fields(task, event)
    _apply_integer_field(task, event, 'commit_cadence_minutes')
    _apply_status_field(task, event)
    _apply_integer_field(task, event, 'priority')
    _apply_transition_fields(task, event)
    _apply_handoff_fields(task, event)


def _apply_text_fields(task: Dict, event: Dict) -> None:
    """Apply direct text fields from one task event."""
    for field_name, require_value in _TASK_TEXT_FIELDS:
        if not event_has(event, field_name):
            continue
        value = event_text(event, field_name)
        if require_value and not value:
            continue
        task[field_name] = value


def _apply_acceptance_field(task: Dict, event: Dict) -> None:
    """Apply normalized acceptance rows from one task event."""
    if event_has(event, 'acceptance'):
        task['acceptance'] = normalize_task_acceptance_rows(event_value(event, 'acceptance'))


def _apply_dependency_fields(task: Dict, event: Dict) -> None:
    """Apply normalized dependency identifiers from one task event."""
    if event_has(event, 'depends_on_task_ids'):
        task['depends_on_task_ids'] = normalize_task_ids(event_value(event, 'depends_on_task_ids'))
        return
    if event_has(event, 'depends_on'):
        task['depends_on_task_ids'] = normalize_task_ids(event_value(event, 'depends_on'))


def _apply_context_ref_fields(task: Dict, event: Dict) -> None:
    """Apply normalized context references from one task event."""
    if event_has(event, 'context_refs'):
        task['context_refs'] = normalize_context_refs(event_value(event, 'context_refs'))
        return
    if event_has(event, 'context_ref'):
        task['context_refs'] = normalize_context_refs(event_value(event, 'context_ref'))


def _apply_file_fields(task: Dict, event: Dict) -> None:
    """Apply normalized task file lists from one task event."""
    if event_has(event, 'files'):
        task['files'] = normalize_files(event_value(event, 'files'))
    if event_has(event, 'shared_files'):
        task['shared_files'] = normalize_files(event_value(event, 'shared_files'))


def _apply_integer_field(task: Dict, event: Dict, field_name: str) -> None:
    """Apply one integer-like event field when present."""
    if event_has(event, field_name):
        task[field_name] = _event_int(event, field_name)


def _apply_status_field(task: Dict, event: Dict) -> None:
    """Apply a valid control-plane status from one task event."""
    status = event_text(event, 'status')
    if event_has(event, 'status') and status in STATUS_ORDER:
        task['status'] = status


def _apply_transition_fields(task: Dict, event: Dict) -> None:
    """Apply normalized transition contract rows from one task event."""
    if event_has(event, 'transitions'):
        task['transitions'] = normalize_transition_contract_rows(event_value(event, 'transitions'))


def _apply_handoff_fields(task: Dict, event: Dict) -> None:
    """Apply handoff continuity surfaces from one task event."""
    if handoff_locator_fields_present(event):
        task['handoff_json_ref'] = resolve_handoff_json_ref_fields(event)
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
