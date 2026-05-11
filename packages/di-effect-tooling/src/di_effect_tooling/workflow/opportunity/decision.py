"""Decision helpers for opportunity workflows.

Responsibility: rank opportunities, project decision fields, and build stable trace payloads.
Usage: import from workflow opportunity discovery and sync planners.
Boundary: pure in-memory decision logic only; no file IO or provider mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from typing_extensions import Protocol

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.numbers import normalize_float
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

_DetailsResolver = Callable[[Mapping[str, object], int, int], Dict[str, object]]
_ValuesResolver = Callable[[Mapping[str, object]], Sequence[str]]


class _SortKey(Protocol):
    def __lt__(self, other: object) -> bool:
        """Return whether this key sorts before another key."""
        ...


# ============================================================================
# Public API
# ============================================================================


@frozen
class ProjectedFieldSpec:
    """Field projection rule used by opportunity payload builders."""

    name: str
    kind: str = 'raw'
    default: object = None
    fallback_keys: Tuple[str, ...] = ()
    precision: Optional[int] = None


@frozen
class RankedSelectionProfile:
    """Selection policy for deterministic ranked opportunity picks."""

    item_key_resolver: Callable[[Mapping[str, object]], str]
    item_sort_key: Callable[[Mapping[str, object]], _SortKey]
    default_selected_by: Sequence[str] = ()
    selection_details_resolver: Optional[
        Callable[[Mapping[str, object], int, int], Mapping[str, object]]
    ] = None
    selected_by_field: str = 'selected_by'
    seed_first_reason: str = 'top_score_seed'
    fill_reason: str = 'rank_fill'
    coverage_order: Sequence[str] = ()
    coverage_values_resolver: Optional[Callable[[Mapping[str, object]], Sequence[str]]] = None
    coverage_reason_builder: Optional[Callable[[str], str]] = None


def build_linear_utility(
    *,
    positive_terms: Optional[Mapping[str, float]] = None,
    penalty_terms: Optional[Mapping[str, float]] = None,
    scale: float = 100.0,
) -> Dict[str, object]:
    """Build a deterministic linear utility payload."""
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
    """Build selection trace payload for selected opportunities."""
    reasons = [str(reason) for reason in selected_by if str(reason).strip()]
    payload: Dict[str, object] = {
        'selected_by': reasons,
        'utility_score': normalize_float(utility.get('utility_score')),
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
    """Build filter trace payload for filtered opportunities."""
    payload: Dict[str, object] = {
        'reason': str(reason),
        'utility_score': normalize_float(utility.get('utility_score')),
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
    """Resolve utility payload and stable utility score from mixed sources."""
    normalized: Dict[str, object]
    if isinstance(utility, Mapping) and utility:
        normalized = mapping_or_empty(utility)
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


def build_mapping_projection(
    source: Mapping[str, object],
    *,
    static_fields: Optional[Mapping[str, object]] = None,
    field_specs: Sequence[ProjectedFieldSpec] = (),
) -> Dict[str, object]:
    """Project a mapping with explicit coercion and fallback rules."""
    payload: Dict[str, object] = dict(static_fields or {})
    for spec in field_specs:
        raw = _resolve_field_value(source, spec)
        payload[spec.name] = _coerce_projected_value(raw, spec)
    return payload


def build_ranked_selection_details_resolver(
    *,
    static_fields: Optional[Mapping[str, object]] = None,
    int_fields: Sequence[str] = (),
    list_fields: Sequence[str] = (),
) -> _DetailsResolver:
    """Build a resolver that emits stable rank/top and selected item details."""

    def _resolve(item: Mapping[str, object], rank: int, top: int) -> Dict[str, object]:
        details: Dict[str, object] = {'rank': rank, 'top': top}
        details.update(static_fields or {})
        for field in int_fields:
            details[field] = _parse_int_or_default(item.get(field), 0)
        for field in list_fields:
            value = item.get(field)
            if isinstance(value, (list, tuple)):
                details[field] = list(value)
            else:
                details[field] = []
        return details

    return _resolve


def build_list_field_values_resolver(field_name: str) -> _ValuesResolver:
    """Build a resolver that returns list values from one mapping field."""

    def _resolve(item: Mapping[str, object]) -> Sequence[str]:
        value = item.get(field_name)
        if not isinstance(value, list):
            return ()
        return [str(entry) for entry in value]

    return _resolve


def select_ranked_items(
    rows: Iterable[Mapping[str, object]],
    *,
    top: int,
    profile: RankedSelectionProfile,
) -> List[Dict[str, object]]:
    """Select ranked opportunities with optional first-seed and coverage guarantees."""
    ranked = [mapping_or_empty(row) for row in sorted(rows, key=profile.item_sort_key)]
    limit = max(0, int(top))
    if limit == 0:
        return []
    reasons_by_key: Dict[str, List[str]] = {}
    selected_keys: List[str] = []
    if ranked and profile.seed_first_reason:
        _select_item(ranked[0], profile.seed_first_reason, profile, reasons_by_key, selected_keys)
    _select_coverage_items(ranked, profile, reasons_by_key, selected_keys)
    for item in ranked:
        if len(selected_keys) >= limit:
            break
        _select_item(item, profile.fill_reason, profile, reasons_by_key, selected_keys)
    selected_key_set = set(selected_keys[:limit])
    selected = [item for item in ranked if profile.item_key_resolver(item) in selected_key_set]
    selected = selected[:limit]
    details_resolver = (
        profile.selection_details_resolver or build_ranked_selection_details_resolver()
    )
    for rank, item in enumerate(selected, start=1):
        key = profile.item_key_resolver(item)
        reasons = reasons_by_key.get(key) or [str(reason) for reason in profile.default_selected_by]
        item[profile.selected_by_field] = reasons
        details = details_resolver(item, rank, limit)
        item['selection_trace'] = build_selection_trace(
            selected_by=reasons,
            utility=_item_utility(item),
            details=details,
        )
    return selected


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_field_value(source: Mapping[str, object], spec: ProjectedFieldSpec) -> object:
    if spec.name in source:
        return source[spec.name]
    for key in spec.fallback_keys:
        if key in source:
            return source[key]
    return spec.default


def _coerce_projected_value(value: object, spec: ProjectedFieldSpec) -> object:
    kind = spec.kind.strip().lower()
    if kind == 'int':
        return _parse_int_or_default(value, _parse_int_or_default(spec.default, 0))
    if kind == 'number':
        return _normalize_number(value, spec.default)
    if kind == 'float':
        result = _parse_float_or_default(value, _parse_float_or_default(spec.default, 0.0))
        return round(result, spec.precision) if spec.precision is not None else result
    if kind == 'bool':
        return _normalize_bool(value, spec.default)
    if kind == 'list':
        return _normalize_list(value, spec.default)
    if kind == 'mapping':
        return (
            mapping_or_empty(value)
            if isinstance(value, Mapping)
            else mapping_or_empty(spec.default)
        )
    if kind == 'str':
        if value is None:
            value = spec.default
        return '' if value is None else str(value)
    return value


def _normalize_number(value: object, default: object) -> object:
    number = _parse_float_optional(value)
    if number is None:
        number = _parse_float_or_default(default, 0.0)
    if float(number).is_integer():
        return int(number)
    return number


def _normalize_bool(value: object, default: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in ('1', 'true', 'yes', 'on'):
            return True
        if normalized in ('0', 'false', 'no', 'off'):
            return False
    if value is None:
        return bool(default)
    return bool(value)


def _normalize_list(value: object, default: object) -> List[object]:
    if isinstance(value, list):
        return list(value)
    if isinstance(value, tuple):
        return list(value)
    if isinstance(default, list):
        return list(default)
    if isinstance(default, tuple):
        return list(default)
    return []


def _select_coverage_items(
    ranked: Sequence[Mapping[str, object]],
    profile: RankedSelectionProfile,
    reasons_by_key: Dict[str, List[str]],
    selected_keys: List[str],
) -> None:
    if not profile.coverage_order or profile.coverage_values_resolver is None:
        return
    reason_builder = profile.coverage_reason_builder or str
    for coverage_value in profile.coverage_order:
        for item in ranked:
            values = set(profile.coverage_values_resolver(item))
            if coverage_value not in values:
                continue
            _select_item(
                item, reason_builder(str(coverage_value)), profile, reasons_by_key, selected_keys
            )
            break


def _select_item(
    item: Mapping[str, object],
    reason: str,
    profile: RankedSelectionProfile,
    reasons_by_key: Dict[str, List[str]],
    selected_keys: List[str],
) -> None:
    key = profile.item_key_resolver(item)
    if not key:
        return
    reasons = reasons_by_key.setdefault(key, [])
    if reason and reason not in reasons:
        reasons.append(reason)
    if key not in selected_keys:
        selected_keys.append(key)


def _item_utility(item: Mapping[str, object]) -> Dict[str, object]:
    score = item.get('utility_score', item.get('score', 0.0))
    return {'utility_score': normalize_float(score)}


def _normalized_terms(terms: Optional[Mapping[str, float]]) -> Dict[str, float]:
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


def _parse_int_or_default(value: object, default: int) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float, str, bytes, bytearray)):
        try:
            return int(value)
        except (OverflowError, TypeError, ValueError):
            return default
    return default


def _parse_float_or_default(value: object, default: float) -> float:
    parsed = _parse_float_optional(value)
    return parsed if parsed is not None else float(default)


def _parse_float_optional(value: object) -> Optional[float]:
    if isinstance(value, bool):
        return float(int(value))
    if isinstance(value, (int, float, str, bytes, bytearray)):
        try:
            return float(value)
        except (TypeError, ValueError):
            return None
    return None
