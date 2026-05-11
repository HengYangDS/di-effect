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

from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.json.parse import parse_json_mapping

# ============================================================================
# Public API
# ============================================================================


def filter_plans(plans: Iterable[dict], filter_value: Optional[str]) -> List[dict]:
    """Filter plan snapshots by status."""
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
    """Load a plan cache snapshot from JSON input."""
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
