"""Shared work-tracking state-mirror planning and apply helpers.

Responsibility: Build normalized mirror plans and provider mutation payloads.
Usage: Import from scripts or CLI surfaces that explicitly mirror state across providers.
Boundary: Provider-agnostic planning and adapter dispatch only; env overlay and report I/O stay with callers.
"""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Mapping

from di_effect_tooling.work_tracking.tasks import create_work_item
from di_effect_tooling.work_tracking.tasks import transition_work_item
from di_effect_tooling.work_tracking.tasks import update_work_item

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_STATE_MIRROR_OWNER',
    'STATE_MIRROR_FIELDS',
    'apply_state_mirror_plan',
    'build_state_mirror_plan',
    'build_state_mirror_task_payload',
    'collect_state_mirror_errors',
    'count_state_mirror_actions',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_STATE_MIRROR_OWNER = 'work-tracking-mirror-bot'
STATE_MIRROR_FIELDS = ('title', 'scope', 'priority', 'status')

# ============================================================================
# Public API
# ============================================================================


def collect_state_mirror_errors(
    *,
    source_meta: Mapping[str, object],
    target_meta: Mapping[str, object],
) -> List[str]:
    """Collect structured state-load errors from source and target metadata.

    Args:
        source_meta (Mapping[str, object]): Source-provider state metadata.
        target_meta (Mapping[str, object]): Target-provider state metadata.

    Returns:
        List[str]: Stable state-load error lines.
    """
    errors: List[str] = []
    source_error = str(source_meta.get('state_error') or '').strip()
    if source_error:
        errors.append('source provider state load failed: {0}'.format(source_error))
    target_error = str(target_meta.get('state_error') or '').strip()
    if target_error:
        errors.append('target provider state load failed: {0}'.format(target_error))
    return errors


def count_state_mirror_actions(plan: List[Dict[str, object]]) -> Dict[str, int]:
    """Count planned action types for report summaries.

    Args:
        plan (List[Dict[str, object]]): Mirror action plan rows.

    Returns:
        Dict[str, int]: Counts keyed by normalized action token.
    """
    counts: Dict[str, int] = {}
    for item in plan:
        action = str(item.get('action') or '').strip().lower()
        if not action:
            continue
        counts[action] = int(counts.get(action, 0)) + 1
    return counts


def build_state_mirror_plan(
    *,
    source_provider: str,
    target_provider: str,
    source_state: Mapping[str, Mapping[str, object]],
    target_state: Mapping[str, Mapping[str, object]],
    prune_stale: bool,
) -> List[Dict[str, object]]:
    """Build a normalized mirror action plan.

    Args:
        source_provider (str): Provider being read.
        target_provider (str): Provider being written.
        source_state (Mapping[str, Mapping[str, object]]): Source task mapping.
        target_state (Mapping[str, Mapping[str, object]]): Target task mapping.
        prune_stale (bool): Whether target-only tasks should be closed.

    Returns:
        List[Dict[str, object]]: Ordered action plan rows.
    """
    source_map = _string_key_map(source_state)
    target_map = _string_key_map(target_state)
    actions: List[Dict[str, object]] = []

    source_ids = sorted(source_map.keys())
    target_ids = sorted(target_map.keys())
    source_set = set(source_ids)
    target_set = set(target_ids)

    for task_id in source_ids:
        source_row = _normalized_row(task_id, source_map.get(task_id, {}))
        target_row = _normalized_row(task_id, target_map.get(task_id, {}))
        if task_id not in target_set:
            actions.append(
                {
                    'action': 'create',
                    'task_id': task_id,
                    'source_provider': source_provider,
                    'target_provider': target_provider,
                    'payload': source_row,
                }
            )
            continue
        field_diff = _field_diff(source_row=source_row, target_row=target_row)
        if any(item in field_diff for item in ('title', 'scope', 'priority')):
            actions.append(
                {
                    'action': 'update',
                    'task_id': task_id,
                    'source_provider': source_provider,
                    'target_provider': target_provider,
                    'payload': source_row,
                    'field_diff': field_diff,
                }
            )
        if 'status' in field_diff:
            actions.append(
                {
                    'action': 'transition',
                    'task_id': task_id,
                    'source_provider': source_provider,
                    'target_provider': target_provider,
                    'payload': source_row,
                    'field_diff': field_diff,
                }
            )

    if prune_stale:
        for task_id in sorted(target_set - source_set):
            target_row = _normalized_row(task_id, target_map.get(task_id, {}))
            actions.append(
                {
                    'action': 'close-stale',
                    'task_id': task_id,
                    'source_provider': source_provider,
                    'target_provider': target_provider,
                    'payload': target_row,
                }
            )
    return actions


def apply_state_mirror_plan(
    *,
    plan: List[Dict[str, object]],
    apply: bool,
    target_provider: str,
    owner: str,
) -> List[Dict[str, object]]:
    """Apply or preview one mirror action plan.

    Args:
        plan (List[Dict[str, object]]): Planned mirror actions.
        apply (bool): Whether provider mutations should run.
        target_provider (str): Provider to mutate.
        owner (str): Owner field applied to provider payloads.

    Returns:
        List[Dict[str, object]]: Action execution rows.
    """
    actions: List[Dict[str, object]] = []
    for item in plan:
        action = str(item.get('action') or '')
        task_id = str(item.get('task_id') or '')
        payload = item.get('payload')
        normalized = payload if isinstance(payload, dict) else {}
        if not apply:
            actions.append(
                {
                    'action': action,
                    'task_id': task_id,
                    'status': 'planned',
                    'message': '',
                }
            )
            continue
        try:
            request = build_state_mirror_task_payload(
                task_id=task_id,
                row=normalized,
                owner=owner,
                action=action,
            )
            result = _apply_one_state_mirror_action(
                action=action,
                payload=request,
                target_provider=target_provider,
            )
            ok = int(result) == 0
            actions.append(
                {
                    'action': action,
                    'task_id': task_id,
                    'status': 'ok' if ok else 'failed',
                    'message': '',
                }
            )
        except (ValueError, RuntimeError) as exc:
            actions.append(
                {
                    'action': action,
                    'task_id': task_id,
                    'status': 'failed',
                    'message': str(exc),
                }
            )
    return actions


def build_state_mirror_task_payload(
    *,
    task_id: str,
    row: Mapping[str, object],
    owner: str,
    action: str,
) -> SimpleNamespace:
    """Build one provider task payload from a normalized mirror row.

    Args:
        task_id (str): Task identifier.
        row (Mapping[str, object]): Normalized task row.
        owner (str): Owner token applied to provider payloads.
        action (str): Mirror action type.

    Returns:
        SimpleNamespace: Provider adapter payload.
    """
    status = str(row.get('status') or 'next').strip().lower() or 'next'
    if action == 'close-stale':
        status = 'done'
    title = str(row.get('title') or '').strip() or task_id
    scope = str(row.get('scope') or '').strip() or 'work-tracking-sync'
    priority = _safe_positive_int(row.get('priority'), default=2)
    reason = 'mirror {0} for task {1}'.format(action, task_id)
    return SimpleNamespace(
        task_id=task_id,
        title=title,
        status=status,
        scope=scope,
        owner=str(owner or DEFAULT_STATE_MIRROR_OWNER),
        goal='Mirror task state across providers.',
        acceptance=['Source and target providers have aligned lifecycle fields.'],
        risk_budget='low',
        commit_type='chore',
        priority=priority,
        files='',
        reason=reason,
        agent=DEFAULT_STATE_MIRROR_OWNER,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _apply_one_state_mirror_action(
    *,
    action: str,
    payload: SimpleNamespace,
    target_provider: str,
) -> int:
    """Apply one normalized mirror action through provider adapters.

    Args:
        action (str): Mirror action type.
        payload (SimpleNamespace): Provider operation payload.
        target_provider (str): Target provider name.

    Returns:
        int: Provider adapter exit code.
    """
    if action == 'create':
        return create_work_item(payload, provider=target_provider)
    if action == 'update':
        return update_work_item(payload, provider=target_provider)
    return transition_work_item(payload, provider=target_provider)


def _field_diff(
    *,
    source_row: Mapping[str, object],
    target_row: Mapping[str, object],
) -> Dict[str, Dict[str, object]]:
    """Compute source/target field deltas for mirror fields.

    Args:
        source_row (Mapping[str, object]): Source task row.
        target_row (Mapping[str, object]): Target task row.

    Returns:
        Dict[str, Dict[str, object]]: Changed fields with source/target values.
    """
    diff: Dict[str, Dict[str, object]] = {}
    for field in STATE_MIRROR_FIELDS:
        source_value = source_row.get(field)
        target_value = target_row.get(field)
        if source_value != target_value:
            diff[field] = {
                'source': source_value,
                'target': target_value,
            }
    return diff


def _normalized_row(task_id: str, raw: Mapping[str, object]) -> Dict[str, object]:
    """Normalize one task row for state-mirror planning.

    Args:
        task_id (str): Task identifier.
        raw (Mapping[str, object]): Raw provider row.

    Returns:
        Dict[str, object]: Normalized mirror row.
    """
    title = str(raw.get('title') or '').strip()
    scope = str(raw.get('scope') or '').strip()
    status = str(raw.get('status') or '').strip().lower() or 'next'
    priority = _safe_positive_int(raw.get('priority'), default=0)
    return {
        'task_id': task_id,
        'title': title,
        'scope': scope,
        'status': status,
        'priority': priority,
    }


def _string_key_map(rows: Mapping[str, Mapping[str, object]]) -> Dict[str, Dict[str, object]]:
    """Normalize one state mapping to string keys and dict values.

    Args:
        rows (Mapping[str, Mapping[str, object]]): Raw provider task mapping.

    Returns:
        Dict[str, Dict[str, object]]: Normalized state mapping.
    """
    normalized: Dict[str, Dict[str, object]] = {}
    for key, value in rows.items():
        task_id = str(key).strip()
        if not task_id:
            continue
        row = value if isinstance(value, dict) else {}
        normalized[task_id] = dict(row)
    return normalized


def _safe_positive_int(raw: object, *, default: int) -> int:
    """Parse one positive integer with fallback.

    Args:
        raw (object): Candidate value.
        default (int): Fallback value.

    Returns:
        int: Parsed positive integer or the fallback.
    """
    try:
        value = int(str(raw or '').strip())
    except ValueError:
        return default
    if value < 1:
        return default
    return value
