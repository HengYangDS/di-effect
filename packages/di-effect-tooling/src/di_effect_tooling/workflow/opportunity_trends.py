"""Trend helpers for opportunity discovery workflows.

Responsibility: Provide reusable trend/mapping logic for score-based opportunities.
Usage: Reuse in maintenance scripts that compare current vs previous opportunity snapshots.
Boundary: Pure in-memory transforms on report payload dictionaries.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import Optional

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'apply_score_trends',
    'build_previous_item_map',
    'build_previous_score_map',
]

# ============================================================================
# Public API
# ============================================================================


def build_previous_score_map(
    previous_payload: Dict[str, object],
    *,
    key_field: str,
    score_field: str = 'score',
) -> Dict[str, int]:
    """Build ``key -> score`` mapping from a previous payload snapshot.

    Args:
        previous_payload (Dict[str, object]): Previous report payload.
        key_field (str): Opportunity key field name.
        score_field (str): Score field name.

    Returns:
        Dict[str, int]: Normalized key/score mapping.
    """
    rows = previous_payload.get('opportunities')
    if not isinstance(rows, list):
        return {}
    result: Dict[str, int] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        key = str(row.get(key_field) or '')
        if not key:
            continue
        result[key] = int(row.get(score_field) or 0)
    return result


def build_previous_item_map(
    previous_payload: Dict[str, object],
    *,
    key_field: str,
) -> Dict[str, Dict[str, object]]:
    """Build ``key -> row`` mapping from previous opportunities.

    Args:
        previous_payload (Dict[str, object]): Previous report payload.
        key_field (str): Opportunity key field name.

    Returns:
        Dict[str, Dict[str, object]]: Mapping for fast lookups.
    """
    rows = previous_payload.get('opportunities')
    if not isinstance(rows, list):
        return {}
    result: Dict[str, Dict[str, object]] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        key = str(row.get(key_field) or '')
        if key:
            result[key] = row
    return result


def apply_score_trends(
    opportunities: Iterable[Dict[str, object]],
    *,
    previous_payload: Dict[str, object],
    key_field: str,
    score_field: str = 'score',
    trend_field: str = 'trend',
    delta_field: Optional[str] = None,
) -> None:
    """Apply trend labels by comparing current scores against previous snapshot.

    Args:
        opportunities (Iterable[Dict[str, object]]): Current opportunities.
        previous_payload (Dict[str, object]): Previous report payload.
        key_field (str): Opportunity key field name.
        score_field (str): Score field name.
        trend_field (str): Trend output field name.
        delta_field (Optional[str]): Optional score-delta output field name.
    """
    previous_scores = build_previous_score_map(
        previous_payload,
        key_field=key_field,
        score_field=score_field,
    )
    for item in opportunities:
        key = str(item.get(key_field) or '')
        score = int(item.get(score_field) or 0)
        previous_score = previous_scores.get(key)
        if previous_score is None:
            item[trend_field] = 'new'
            if delta_field is not None:
                item[delta_field] = None
            continue
        delta = score - previous_score
        if delta > 0:
            item[trend_field] = 'up'
        elif delta < 0:
            item[trend_field] = 'down'
        else:
            item[trend_field] = 'flat'
        if delta_field is not None:
            item[delta_field] = delta
