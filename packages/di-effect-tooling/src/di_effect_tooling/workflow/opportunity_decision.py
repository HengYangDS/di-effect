"""Decision and utility helpers for opportunity workflows.

Responsibility: Provide reusable utility scoring and decision-trace construction.
Usage: Reuse in discovery/sync scripts to emit deterministic selected/filtered traces.
Boundary: Pure in-memory transforms with no IO side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_filter_trace',
    'build_linear_utility',
    'build_selection_trace',
]

# ============================================================================
# Public API
# ============================================================================


def build_linear_utility(
    *,
    positive_terms: Optional[Mapping[str, float]] = None,
    penalty_terms: Optional[Mapping[str, float]] = None,
    scale: float = 100.0,
) -> Dict[str, object]:
    """Build a deterministic linear utility payload.

    Args:
        positive_terms (Optional[Mapping[str, float]]): Positive utility terms.
        penalty_terms (Optional[Mapping[str, float]]): Penalty utility terms.
        scale (float): Output scale multiplier.

    Returns:
        Dict[str, object]: Utility payload with normalized terms and `utility_score`.
    """
    positives = _normalized_terms(positive_terms)
    penalties = _normalized_terms(penalty_terms)
    positive_total = sum(positives.values())
    penalty_total = sum(penalties.values())
    raw = positive_total - penalty_total
    utility = raw * float(scale)
    return {
        'positive_terms': dict(sorted(positives.items(), key=lambda item: item[0])),
        'penalty_terms': dict(sorted(penalties.items(), key=lambda item: item[0])),
        'positive_total': round(positive_total, 6),
        'penalty_total': round(penalty_total, 6),
        'raw': round(raw, 6),
        'scale': float(scale),
        'utility_score': round(utility, 3),
    }


def build_selection_trace(
    *,
    selected_by: Sequence[str],
    utility: Mapping[str, object],
    details: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build selection trace payload for selected opportunities.

    Args:
        selected_by (Sequence[str]): Ordered deterministic selection reasons.
        utility (Mapping[str, object]): Utility payload with `utility_score`.
        details (Optional[Mapping[str, object]]): Optional trace metadata.

    Returns:
        Dict[str, object]: Stable selection trace payload.
    """
    reasons = [str(reason) for reason in selected_by if str(reason).strip()]
    payload: Dict[str, object] = {
        'selected_by': reasons,
        'utility_score': _coerce_float(utility.get('utility_score')),
    }
    if isinstance(details, Mapping) and details:
        payload['details'] = dict(details)
    return payload


def build_filter_trace(
    *,
    reason: str,
    utility: Mapping[str, object],
    details: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Build filter trace payload for filtered opportunities.

    Args:
        reason (str): Primary filter reason key.
        utility (Mapping[str, object]): Utility payload with `utility_score`.
        details (Optional[Mapping[str, object]]): Optional filter metadata.

    Returns:
        Dict[str, object]: Stable filter trace payload.
    """
    payload: Dict[str, object] = {
        'reason': str(reason),
        'utility_score': _coerce_float(utility.get('utility_score')),
    }
    if isinstance(details, Mapping) and details:
        payload['details'] = dict(details)
    return payload


# ============================================================================
# Private Helpers
# ============================================================================


def _normalized_terms(terms: Optional[Mapping[str, float]]) -> Dict[str, float]:
    """Return normalized non-negative term map.

    Args:
        terms (Optional[Mapping[str, float]]): Raw term map.

    Returns:
        Dict[str, float]: Normalized non-negative term values keyed by name.
    """
    if not isinstance(terms, Mapping):
        return {}
    normalized: Dict[str, float] = {}
    for key, raw in terms.items():
        name = str(key).strip()
        if not name:
            continue
        try:
            value = float(raw)
        except (TypeError, ValueError):
            continue
        normalized[name] = max(0.0, value)
    return normalized


def _coerce_float(value: object, *, default: float = 0.0) -> float:
    """Coerce value to float with safe fallback.

    Args:
        value (object): Raw value to parse.
        default (float): Fallback value when parsing fails.

    Returns:
        float: Parsed float or fallback.
    """
    if isinstance(value, (int, float, str, bytes, bytearray)):
        try:
            return float(value)
        except (TypeError, ValueError):
            return float(default)
    return float(default)
