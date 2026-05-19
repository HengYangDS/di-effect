"""Task-state derivation helpers for control-plane runtime state.

Responsibility: Derive task states from compact control-plane tasks, leases, and events.
Usage: Call `build_state_projection()` from board and doctor views.
Boundary: Pure read-model derivation only; no persistence or side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any

from di_effect_contracts.repo.events.lease import is_lease_release_event_type
from di_effect_contracts.repo.events.rows import event_text

# ============================================================================
# Types and Constants
# ============================================================================

STATE_PROJECTION_ORDER = (
    'intake',
    'ready',
    'leased',
    'implementing',
    'validating',
    'review_required',
    'committable',
    'merged',
    'learned',
    'blocked',
)
_REQUIRED_CONTRACT_FIELDS = ('scope', 'goal', 'acceptance', 'risk_budget', 'responsible_agent_id')
_MERGED_EVENT_TYPES = ('merge', 'merged', 'push')
_COMMIT_EVENT_TYPES = ('commit.execute', 'commit.plan')
_VALIDATION_SUCCESS_RESULTS = ('ok', 'pass', 'passed', 'success')
_GATE_BLOCKED_RESULTS = ('fail', 'failed', 'error', 'blocked')
_NOTE_PREFIX_SIGNALS = (
    ('committable', ('commit ',)),
    ('merged', ('push ',)),
)
_NOTE_CONTAINS_SIGNALS = (
    ('validating', ('validate', 'policy gate', 'test gate')),
    ('review_required', ('review required', 'manual approval')),
    ('learned', ('learned', 'retrospective', 'postmortem')),
    ('gate_blocked', ('gate blocked', 'policy conflict', 'revisit')),
)

# ============================================================================
# Public API
# ============================================================================


def build_state_projection(
    tasks: dict[str, dict[str, Any]],
    leases: dict[str, dict[str, Any]],
    events: list[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    """Project task states for each task."""
    signals_by_task = _collect_signals(events)
    projected: dict[str, dict[str, Any]] = {}
    for task_id in sorted(tasks):
        task = tasks[task_id]
        lease = leases.get(task_id)
        signals = signals_by_task.get(task_id, _empty_signals())
        blocked_dependencies = _unresolved_dependency_ids(task, tasks)
        state, reason, missing_fields = _project_task_state(
            task,
            lease,
            signals,
            blocked_dependencies=blocked_dependencies,
        )
        projected[task_id] = {
            'state': state,
            'reason': reason,
            'missing_fields': missing_fields,
            'blocked_dependencies': blocked_dependencies,
            'stale_lease': bool(lease and lease.get('stale')),
        }
    return projected


def state_projection_counts(projection: dict[str, dict[str, Any]]) -> dict[str, int]:
    """Return counts by projected task state."""
    counts = dict.fromkeys(STATE_PROJECTION_ORDER, 0)
    for entry in projection.values():
        state = str(entry.get('state') or '')
        if state in counts:
            counts[state] += 1
    return counts


def state_projection_warnings(
    tasks: dict[str, dict[str, Any]],
    projection: dict[str, dict[str, Any]],
) -> list[str]:
    """Return warnings derived from task-state projection."""
    warnings: list[str] = []
    for task_id in sorted(projection):
        task_projection = projection[task_id]
        state = str(task_projection.get('state') or '')
        if state == 'intake':
            missing = task_projection.get('missing_fields') or []
            missing_text = ', '.join([str(item) for item in missing])
            warnings.append(f'Task {task_id} is intake; missing fields: {missing_text}.')
        blocked_dependencies = task_projection.get('blocked_dependencies') or []
        if blocked_dependencies:
            warnings.append(
                'Task {} is blocked by unresolved dependencies: {}.'.format(
                    task_id,
                    ', '.join([str(item) for item in blocked_dependencies]),
                )
            )
        if state == 'blocked' and (tasks.get(task_id, {}).get('status') != 'blocked'):
            warnings.append(f'Task {task_id} projected blocked by control signals.')
    return warnings


# ============================================================================
# Private Helpers
# ============================================================================


def _project_task_state(
    task: dict[str, Any],
    lease: dict[str, Any] | None,
    signals: dict[str, bool],
    *,
    blocked_dependencies: list[str],
) -> tuple[str, str, list[str]]:
    status = str(task.get('status') or 'next')
    missing_fields = _missing_contract_fields(task)
    priority_state = _project_priority_task_state(
        status=status,
        signals=signals,
        blocked_dependencies=blocked_dependencies,
        missing_fields=missing_fields,
    )
    if priority_state is not None:
        state, reason = priority_state
        return state, reason, missing_fields
    state, reason = _project_execution_task_state(
        status=status,
        has_active_lease=bool(lease and not lease.get('stale')),
    )
    return state, reason, missing_fields


def _project_priority_task_state(
    *,
    status: str,
    signals: dict[str, bool],
    blocked_dependencies: list[str],
    missing_fields: list[str],
) -> tuple[str, str] | None:
    state_rules = (
        (bool(signals.get('learned')), 'learned', 'learned signal observed'),
        (
            bool(signals.get('merged')) or status == 'done',
            'merged',
            'lease completion or merge signal observed',
        ),
        (bool(blocked_dependencies), 'blocked', 'unresolved dependency signal'),
        (
            status == 'blocked' or bool(signals.get('gate_blocked')),
            'blocked',
            'runtime blocked or gate blocked signal',
        ),
        (bool(missing_fields), 'intake', 'missing required task contract fields'),
        (
            bool(signals.get('review_required')),
            'review_required',
            'review-required signal observed',
        ),
        (bool(signals.get('committable')), 'committable', 'commit-ready signal observed'),
        (bool(signals.get('validating')), 'validating', 'validation signal observed'),
    )
    for condition, state, reason in state_rules:
        if condition:
            return state, reason
    return None


def _project_execution_task_state(
    *,
    status: str,
    has_active_lease: bool,
) -> tuple[str, str]:
    if has_active_lease and status == 'next':
        return 'leased', 'active lease on next task'
    if has_active_lease:
        return 'implementing', 'active lease on in-progress task'
    if status == 'now':
        return 'implementing', 'task is now without active lease'
    return 'ready', 'task contract complete and ready'


def _missing_contract_fields(task: dict[str, Any]) -> list[str]:
    missing: list[str] = []
    for field in _REQUIRED_CONTRACT_FIELDS:
        value = task.get(field)
        if field == 'acceptance':
            if not isinstance(value, list) or not [item for item in value if str(item).strip()]:
                missing.append(field)
            continue
        if not str(value or '').strip():
            missing.append(field)
    return missing


def _unresolved_dependency_ids(
    task: dict[str, Any],
    tasks: dict[str, dict[str, Any]],
) -> list[str]:
    blocked: list[str] = []
    for dependency_id in task.get('depends_on_task_ids') or []:
        dependency_task = tasks.get(str(dependency_id)) or {}
        dependency_status = str(dependency_task.get('status') or 'missing').strip() or 'missing'
        if dependency_status == 'done':
            continue
        blocked.append(str(dependency_id))
    return blocked


def _collect_signals(events: list[dict[str, Any]]) -> dict[str, dict[str, bool]]:
    signals_by_task: dict[str, dict[str, bool]] = {}
    for event in events:
        task_id, event_type = _event_signal_identity(event)
        if not task_id or not event_type:
            continue
        result = event_text(event, 'result').strip().lower()
        signal = signals_by_task.setdefault(task_id, _empty_signals())
        _apply_structured_event_signals(
            signal,
            event=event,
            event_type=event_type,
            result=result,
        )
        if event_type == 'note':
            _apply_note_event_signals(
                signal,
                message=event_text(event, 'message').strip().lower(),
            )
    return signals_by_task


def _event_signal_identity(event: dict[str, Any]) -> tuple[str, str]:
    return (
        event_text(event, 'task_id').strip(),
        event_text(event, 'type').strip(),
    )


def _apply_structured_event_signals(
    signal: dict[str, bool],
    *,
    event: dict[str, Any],
    event_type: str,
    result: str,
) -> None:
    if _is_done_lease_release_event(event, event_type=event_type):
        signal['merged'] = True
    if event_type in _MERGED_EVENT_TYPES:
        signal['merged'] = True
    if event_type in _COMMIT_EVENT_TYPES:
        signal['committable'] = True
    if event_type.startswith('validate.'):
        signal['validating' if result in _VALIDATION_SUCCESS_RESULTS else 'review_required'] = True
    if event_type == 'manual.approval':
        signal['review_required'] = True
    if event_type.startswith('gate.') and result in _GATE_BLOCKED_RESULTS:
        signal['gate_blocked'] = True


def _is_done_lease_release_event(
    event: dict[str, Any],
    *,
    event_type: str,
) -> bool:
    return bool(
        is_lease_release_event_type(event_type) and event_text(event, 'status').strip() == 'done'
    )


def _apply_note_event_signals(
    signal: dict[str, bool],
    *,
    message: str,
) -> None:
    if not message:
        return
    _apply_note_prefix_signals(signal, message=message)
    _apply_note_contains_signals(signal, message=message)


def _apply_note_prefix_signals(
    signal: dict[str, bool],
    *,
    message: str,
) -> None:
    for signal_name, prefixes in _NOTE_PREFIX_SIGNALS:
        if any(message.startswith(prefix) for prefix in prefixes):
            signal[signal_name] = True


def _apply_note_contains_signals(
    signal: dict[str, bool],
    *,
    message: str,
) -> None:
    for signal_name, fragments in _NOTE_CONTAINS_SIGNALS:
        if any(fragment in message for fragment in fragments):
            signal[signal_name] = True


def _empty_signals() -> dict[str, bool]:
    return {
        'validating': False,
        'review_required': False,
        'committable': False,
        'merged': False,
        'learned': False,
        'gate_blocked': False,
    }
