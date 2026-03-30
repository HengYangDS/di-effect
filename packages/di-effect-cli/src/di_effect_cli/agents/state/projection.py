"""Task-state projection helpers for control-plane runtime state.

Responsibility: Project task states from compact control-plane tasks/claims/events.
Usage: Call build_state_projection() from board/doctor views.
Boundary: Pure projection logic; no persistence or side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple
from typing import cast

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'STATE_PROJECTION_ORDER',
    'build_state_projection',
    'state_projection_warnings',
    'state_projection_counts',
]

# ============================================================================
# Types and Constants
# ============================================================================

STATE_PROJECTION_ORDER = (
    'intake',
    'ready',
    'claimed',
    'implementing',
    'validating',
    'review_required',
    'committable',
    'merged',
    'learned',
    'blocked',
)

_REQUIRED_CONTRACT_FIELDS = ('scope', 'goal', 'acceptance', 'risk_budget', 'responsible_agent_id')

# ============================================================================
# Public API
# ============================================================================


def build_state_projection(
    tasks: Dict[str, Dict[str, Any]],
    claims: Dict[str, Dict[str, Any]],
    events: List[Dict[str, Any]],
) -> Dict[str, Dict[str, Any]]:
    """Project task states for each task.

    Args:
        tasks (Dict[str, Dict[str, Any]]): Runtime task map.
        claims (Dict[str, Dict[str, Any]]): Runtime claim map.
        events (List[Dict[str, Any]]): Event stream.

    Returns:
        Dict[str, Dict[str, Any]]: Projection by task id.
    """
    signals_by_task = _collect_signals(events)
    projected: Dict[str, Dict[str, Any]] = {}
    for task_id in sorted(tasks):
        task = tasks[task_id]
        claim = claims.get(task_id)
        signals = signals_by_task.get(task_id, _empty_signals())
        blocked_dependencies = _unresolved_dependency_ids(task, tasks)
        state, reason, missing_fields = _project_task_state(
            task,
            claim,
            signals,
            blocked_dependencies=blocked_dependencies,
        )
        projected[task_id] = {
            'state': state,
            'reason': reason,
            'missing_fields': missing_fields,
            'blocked_dependencies': blocked_dependencies,
            'stale_claim': bool(claim and claim.get('stale')),
        }
    return projected


def state_projection_counts(projection: Dict[str, Dict[str, Any]]) -> Dict[str, int]:
    """Return counts by projected task state.

    Args:
        projection (Dict[str, Dict[str, Any]]): Projection mapping keyed by task id.

    Returns:
        Dict[str, int]: Counts keyed by projected task state.
    """
    counts = cast(Dict[str, int], dict.fromkeys(STATE_PROJECTION_ORDER, 0))
    for entry in projection.values():
        state = str(entry.get('state') or '')
        if state in counts:
            counts[state] += 1
    return counts


def state_projection_warnings(
    tasks: Dict[str, Dict[str, Any]],
    projection: Dict[str, Dict[str, Any]],
) -> List[str]:
    """Return warnings derived from task-state projection.

    Args:
        tasks (Dict[str, Dict[str, Any]]): Runtime task map keyed by task id.
        projection (Dict[str, Dict[str, Any]]): Projection mapping keyed by task id.

    Returns:
        List[str]: Warning messages highlighting projection mismatches.
    """
    warnings: List[str] = []
    for task_id in sorted(projection):
        task_projection = projection[task_id]
        state = str(task_projection.get('state') or '')
        if state == 'intake':
            missing = task_projection.get('missing_fields') or []
            missing_text = ', '.join([str(item) for item in missing])
            warnings.append(
                'Task {0} is intake; missing fields: {1}.'.format(task_id, missing_text)
            )
        blocked_dependencies = task_projection.get('blocked_dependencies') or []
        if blocked_dependencies:
            warnings.append(
                'Task {0} is blocked by unresolved dependencies: {1}.'.format(
                    task_id,
                    ', '.join([str(item) for item in blocked_dependencies]),
                )
            )
        if state == 'blocked' and (tasks.get(task_id, {}).get('status') != 'blocked'):
            warnings.append('Task {0} projected blocked by control signals.'.format(task_id))
    return warnings


# ============================================================================
# Private Helpers
# ============================================================================


def _project_task_state(  # noqa: C901, PLR0911
    task: Dict[str, Any],
    claim: Optional[Dict[str, Any]],
    signals: Dict[str, bool],
    *,
    blocked_dependencies: List[str],
) -> Tuple[str, str, List[str]]:
    status = str(task.get('status') or 'next')
    missing_fields = _missing_contract_fields(task)
    has_active_claim = bool(claim and not claim.get('stale'))

    if signals.get('learned'):
        return 'learned', 'learned signal observed', missing_fields
    if signals.get('merged') or status == 'done':
        return 'merged', 'release done or merge signal observed', missing_fields
    if blocked_dependencies:
        return 'blocked', 'unresolved dependency signal', missing_fields
    if status == 'blocked' or signals.get('gate_blocked'):
        return 'blocked', 'runtime blocked or gate blocked signal', missing_fields
    if missing_fields:
        return 'intake', 'missing required task contract fields', missing_fields
    if signals.get('review_required'):
        return 'review_required', 'review-required signal observed', missing_fields
    if signals.get('committable'):
        return 'committable', 'commit-ready signal observed', missing_fields
    if signals.get('validating'):
        return 'validating', 'validation signal observed', missing_fields
    if has_active_claim and status == 'next':
        return 'claimed', 'active claim on next task', missing_fields
    if has_active_claim:
        return 'implementing', 'active claim on in-progress task', missing_fields
    if status == 'now':
        return 'implementing', 'task is now without active claim', missing_fields
    return 'ready', 'task contract complete and ready', missing_fields


def _missing_contract_fields(task: Dict[str, Any]) -> List[str]:
    missing: List[str] = []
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
    task: Dict[str, Any],
    tasks: Dict[str, Dict[str, Any]],
) -> List[str]:
    blocked: List[str] = []
    for dependency_id in task.get('depends_on_task_ids') or []:
        dependency_task = tasks.get(str(dependency_id)) or {}
        dependency_status = str(dependency_task.get('status') or 'missing').strip() or 'missing'
        if dependency_status == 'done':
            continue
        blocked.append(str(dependency_id))
    return blocked


def _collect_signals(events: List[Dict[str, Any]]) -> Dict[str, Dict[str, bool]]:  # noqa: C901, PLR0912
    signals_by_task: Dict[str, Dict[str, bool]] = {}
    for event in events:
        task_id = str(_event_field(event, 'task_id') or '').strip()
        if not task_id:
            continue
        event_type = str(_event_field(event, 'type') or '').strip()
        if not event_type:
            continue
        message = str(_event_field(event, 'message') or '').strip().lower()
        result = str(_event_field(event, 'result') or '').strip().lower()
        signal = signals_by_task.setdefault(task_id, _empty_signals())

        if event_type == 'release' and str(_event_field(event, 'status') or '').strip() == 'done':
            signal['merged'] = True
        if event_type in ('merge', 'merged', 'push'):
            signal['merged'] = True
        if event_type in ('commit.execute', 'commit.plan'):
            signal['committable'] = True
        if event_type.startswith('validate.'):
            if result in ('ok', 'pass', 'passed', 'success'):
                signal['validating'] = True
            else:
                signal['review_required'] = True
        if event_type == 'manual.approval':
            signal['review_required'] = True
        if event_type.startswith('gate.') and (result in ('fail', 'failed', 'error', 'blocked')):
            signal['gate_blocked'] = True

        if event_type == 'note':
            if message.startswith('commit '):
                signal['committable'] = True
            if message.startswith('push '):
                signal['merged'] = True
            if 'validate' in message or 'policy gate' in message or 'test gate' in message:
                signal['validating'] = True
            if 'review required' in message or 'manual approval' in message:
                signal['review_required'] = True
            if 'learned' in message or 'retrospective' in message or 'postmortem' in message:
                signal['learned'] = True
            if 'gate blocked' in message or 'policy conflict' in message or 'revisit' in message:
                signal['gate_blocked'] = True
    return signals_by_task


def _event_field(event: Dict[str, Any], key: str) -> Any:
    payload = event.get('payload')
    if isinstance(payload, dict) and key in payload:
        return payload[key]
    return event.get(key)


def _empty_signals() -> Dict[str, bool]:
    return {
        'validating': False,
        'review_required': False,
        'committable': False,
        'merged': False,
        'learned': False,
        'gate_blocked': False,
    }
