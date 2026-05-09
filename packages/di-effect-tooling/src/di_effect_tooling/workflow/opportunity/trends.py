"""Trend helpers for opportunity workflows.

Responsibility: compare current opportunity snapshots with previous score payloads.
Usage: import from opportunity report producers that need score trend labels.
Boundary: pure in-memory transforms on report payload dictionaries.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Optional

from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Public API
# ============================================================================


def build_previous_score_map(
    previous_payload: Mapping[str, object],
    *,
    key_field: str,
    score_field: str = 'score',
) -> Dict[str, int]:
    """Build ``key -> score`` mapping from a previous payload snapshot."""
    rows = previous_payload.get('opportunities')
    if not isinstance(rows, list):
        return {}
    result: Dict[str, int] = {}
    for row in rows:
        row_payload = mapping_or_empty(row)
        if not row_payload:
            continue
        key = str(row_payload.get(key_field) or '')
        if not key:
            continue
        result[key] = int_value(row_payload.get(score_field), default=0)
    return result


def build_previous_item_map(
    previous_payload: Mapping[str, object],
    *,
    key_field: str,
) -> Dict[str, Dict[str, object]]:
    """Build ``key -> row`` mapping from previous opportunities."""
    rows = previous_payload.get('opportunities')
    if not isinstance(rows, list):
        return {}
    result: Dict[str, Dict[str, object]] = {}
    for row in rows:
        row_payload = mapping_or_empty(row)
        if not row_payload:
            continue
        key = str(row_payload.get(key_field) or '')
        if key:
            result[key] = row_payload
    return result


def apply_score_trends(
    opportunities: Iterable[Dict[str, object]],
    *,
    previous_payload: Mapping[str, object],
    key_field: str,
    score_field: str = 'score',
    trend_field: str = 'trend',
    delta_field: Optional[str] = None,
) -> None:
    """Apply score trend labels by comparing current rows with a previous snapshot."""
    previous_scores = build_previous_score_map(
        previous_payload,
        key_field=key_field,
        score_field=score_field,
    )
    for item in opportunities:
        key = str(item.get(key_field) or '')
        score = int_value(item.get(score_field), default=0)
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
