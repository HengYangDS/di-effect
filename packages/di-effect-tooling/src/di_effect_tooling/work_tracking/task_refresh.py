"""Task-refresh comparison helpers.

Responsibility: Compare existing task contract fields with desired sync payloads while allowing high-churn telemetry text to normalize consistently.
Usage: Call from local-first sync planners before updating open work items.
Boundary: Pure field normalization and comparison only; no provider or filesystem IO.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional

from di_effect_contracts.repo.task_kernel_metadata import TASK_KERNEL_METADATA_BOOL_FIELDS
from di_effect_contracts.repo.task_kernel_metadata import TASK_KERNEL_METADATA_LIST_FIELDS
from di_effect_contracts.repo.task_kernel_metadata import normalize_task_kernel_metadata_bool
from di_effect_contracts.repo.task_kernel_metadata import normalize_task_kernel_metadata_snapshot

# ============================================================================
# Exports
# ============================================================================

__all__ = ['normalize_metric_goal_for_refresh', 'open_task_refresh_fields']

_LIST_FIELDS = {
    'acceptance',
    'files',
    *TASK_KERNEL_METADATA_LIST_FIELDS,
}
_BOOL_FIELDS = set(TASK_KERNEL_METADATA_BOOL_FIELDS)

# ============================================================================
# Public API
# ============================================================================


def normalize_metric_goal_for_refresh(value: object) -> str:
    """Remove high-churn telemetry tokens from generated opportunity goals.

    Args:
        value (object): Goal value to normalize.

    Returns:
        str: Goal text with volatile metrics removed.
    """
    text = str(value or '').strip()
    if not text:
        return ''
    normalized = re.sub(
        (
            r',\s*score=.*?,\s*priority=.*?,\s*confidence=.*?,\s*roi=.*?,\s*trend=.*?,\s*'
            r'runs=.*?,\s*ready=.*?(?=\. Rationale:)'
        ),
        '',
        text,
        count=1,
    ).strip()
    rationale_marker = '. Rationale:'
    if rationale_marker in normalized:
        normalized = normalized.split(rationale_marker, 1)[0].strip()
    return normalized


def open_task_refresh_fields(
    *,
    current: Dict[str, object],
    task_spec: Dict[str, object],
    goal_normalizer: Optional[Callable[[object], str]] = None,
) -> List[str]:
    """Return stable material fields that should refresh an open task.

    Args:
        current (Dict[str, object]): Existing task payload.
        task_spec (Dict[str, object]): Desired task payload.
        goal_normalizer (Optional[Callable[[object], str]]): Optional goal normalizer.

    Returns:
        List[str]: Material fields whose normalized values differ.
    """
    desired = {
        'title': str(task_spec.get('title') or ''),
        'goal': str(task_spec.get('goal') or ''),
        'scope': str(task_spec.get('scope') or ''),
        'priority': _normalize_task_field(task_spec.get('priority'), 'priority'),
        'acceptance': _normalize_task_field(task_spec.get('acceptance'), 'acceptance'),
        'risk_budget': str(task_spec.get('risk_budget') or ''),
        'responsible_agent_id': str(task_spec.get('responsible_agent_id') or ''),
        'commit_type': str(task_spec.get('commit_type') or ''),
        'files': _normalize_task_field(task_spec.get('files'), 'files'),
        **normalize_task_kernel_metadata_snapshot(task_spec),
    }
    changed: List[str] = []
    for field, desired_value in desired.items():
        if field not in current:
            continue
        if _normalize_task_field(
            current.get(field),
            field,
            goal_normalizer=goal_normalizer,
        ) != _normalize_task_field(desired_value, field, goal_normalizer=goal_normalizer):
            changed.append(field)
    return changed


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_task_field(
    value: object,
    field: str,
    *,
    goal_normalizer: Optional[Callable[[object], str]] = None,
) -> object:
    """Normalize one task field for stable refresh comparisons.

    Args:
        value (object): Field value.
        field (str): Field name.
        goal_normalizer (Optional[Callable[[object], str]]): Optional goal normalizer.

    Returns:
        object: Normalized comparison value.
    """
    if field in _LIST_FIELDS:
        return _normalized_task_rows(value)
    if field == 'goal' and goal_normalizer is not None:
        return goal_normalizer(value)
    if field == 'priority':
        return _normalized_priority(value)
    if field in _BOOL_FIELDS:
        return normalize_task_kernel_metadata_bool(value)
    return str(value or '').strip()


def _normalized_task_rows(value: object) -> List[str]:
    """Normalize list-like task fields for refresh comparisons."""
    if not isinstance(value, (list, tuple)):
        return []
    return [str(item).strip() for item in value if str(item).strip()]


def _normalized_priority(value: object) -> int:
    """Normalize task priority into a stable int."""
    if isinstance(value, (int, float, str, bytes, bytearray)):
        try:
            return int(value)
        except (TypeError, ValueError):
            return 0
    return 0
