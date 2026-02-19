"""Doctor plan snapshot helpers.

Responsibility: Load and filter plan snapshots for diagnostics.
Usage: Use when implementing plan-related doctor commands.
Boundary: Does not execute plans or mutate runtime state.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import sys
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _has_incompatible_plans(plans: Iterable[dict]) -> bool:
    """Return whether incompatible plans."""
    return any(not plan.get('compatible', True) for plan in plans)


def _filter_plans(plans: Iterable[dict], filter_value: Optional[str]) -> List[dict]:
    """Internal helper for filter plans."""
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


def _load_plan_snapshot(path: str) -> dict:
    """Load plan snapshot."""
    if path == '-':
        raw = sys.stdin.read()
    else:
        raw = Path(path).expanduser().read_text(encoding='utf-8-sig')
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f'Invalid JSON in plan snapshot: {path}') from exc
    if not isinstance(payload, dict):
        raise TypeError('Plan snapshot must be a JSON object.')
    if 'plans' not in payload or not isinstance(payload.get('plans'), list):
        raise ValueError('Plan snapshot missing "plans" list.')
    return payload
