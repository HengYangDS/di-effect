"""Doctor plan snapshot helpers.

Responsibility: Load and filter plan snapshots for diagnostics.
Usage: Use when implementing plan-related doctor commands.
Boundary: Does not execute plans or mutate runtime state.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_stdlib.config.loaders.files import load_json_mapping
from di_effect_stdlib.config.loaders.files import parse_json_mapping

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'filter_plans',
    'has_incompatible_plans',
    'load_plan_snapshot',
]

# ============================================================================
# Public API
# ============================================================================


def has_incompatible_plans(plans: Iterable[dict]) -> bool:
    """Return whether plans include incompatible entries.

    Args:
        plans (Iterable[dict]): Plan snapshots to evaluate.

    Returns:
        bool: True when any plan is incompatible, otherwise False.
    """
    return any(not plan.get('compatible', True) for plan in plans)


def filter_plans(plans: Iterable[dict], filter_value: Optional[str]) -> List[dict]:
    """Filter plan snapshots by status.

    Args:
        plans (Iterable[dict]): Plan snapshots to filter.
        filter_value (Optional[str]): Status selector (all, ok, valid, invalid,
            incompatible).

    Returns:
        List[dict]: Plans matching the filter.

    Raises:
        ValueError: If the filter value is not supported.
    """
    if filter_value is None:
        return list(plans)
    value = filter_value.strip().lower()
    if not value or value == 'all':
        return list(plans)
    if value in ('ok', 'compatible'):
        return [plan for plan in plans if plan.get('compatible', True)]
    if value == 'valid':
        return [plan for plan in plans if plan.get('valid', True)]
    if value == 'invalid':
        return [plan for plan in plans if not plan.get('valid', True)]
    if value == 'incompatible':
        return [
            plan for plan in plans if plan.get('valid', True) and not plan.get('compatible', True)
        ]
    raise ValueError(f'Invalid plan filter: {filter_value}')


def load_plan_snapshot(path: str) -> dict:
    """Load a plan cache snapshot from JSON input.

    Args:
        path (str): Input path or "-" for stdin.

    Returns:
        dict: Parsed snapshot payload.

    Raises:
        ValueError: If the JSON payload is invalid.
        TypeError: If the payload is not a JSON object.
    """
    try:
        if path == '-':
            payload = parse_json_mapping(sys.stdin.read())
        else:
            payload = load_json_mapping(Path(path).expanduser(), encoding='utf-8')
    except ValueError as exc:
        raise ValueError(f'Invalid JSON in plan snapshot: {path}') from exc
    except TypeError as exc:
        raise TypeError('Plan snapshot must be a JSON object.') from exc
    if 'plans' not in payload or not isinstance(payload.get('plans'), list):
        raise ValueError('Plan snapshot missing "plans" list.')
    return payload
