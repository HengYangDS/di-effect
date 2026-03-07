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
    'resolve_utility_payload',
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


def resolve_utility_payload(
    *,
    utility: object,
    utility_score: object = None,
    fallback_positive_terms: Optional[Mapping[str, float]] = None,
    fallback_penalty_terms: Optional[Mapping[str, float]] = None,
    fallback_scale: float = 1.0,
    fallback_score: float = 0.0,
) -> Dict[str, object]:
    """Resolve utility payload and stable utility score from mixed sources.

    Args:
        utility (object): Raw utility payload (dict preferred).
        utility_score (object): Optional explicit utility-score override.
        fallback_positive_terms (Optional[Mapping[str, float]]): Fallback positive terms.
        fallback_penalty_terms (Optional[Mapping[str, float]]): Fallback penalty terms.
        fallback_scale (float): Scale for fallback utility builder.
        fallback_score (float): Score when neither explicit nor payload score exists.

    Returns:
        Dict[str, object]: Mapping with normalized `utility` payload and `utility_score`.
    """
    normalized: Dict[str, object]
    if isinstance(utility, Mapping):
        normalized = dict(utility)
    else:
        normalized = build_linear_utility(
            positive_terms=fallback_positive_terms,
            penalty_terms=fallback_penalty_terms,
            scale=fallback_scale,
        )
    explicit = _parse_float_optional(utility_score)
    payload_score = _parse_float_optional(normalized.get('utility_score'))
    resolved = explicit if explicit is not None else payload_score
    if resolved is None:
        resolved = float(fallback_score)
    score = round(float(resolved), 3)
    normalized['utility_score'] = score
    return {
        'utility': normalized,
        'utility_score': score,
    }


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


def _parse_float_optional(value: object) -> Optional[float]:
    """Parse float when possible, otherwise return None.

    Args:
        value (object): Raw value to parse.

    Returns:
        Optional[float]: Parsed float when valid, otherwise None.
    """
    if isinstance(value, (int, float, str, bytes, bytearray)):
        try:
            return float(value)
        except (TypeError, ValueError):
            return None
    return None
