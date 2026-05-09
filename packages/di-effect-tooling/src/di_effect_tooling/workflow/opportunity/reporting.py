"""Reporting helpers for opportunity workflows.

Responsibility: build report envelopes and stable opportunity trend metrics.
Usage: import from workflow, docs, policy, and work-tracking report producers.
Boundary: pure payload shaping only; persistence remains caller-owned.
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
from typing import Set

from di_effect_stdlib.runtime.time import utc_now
from di_effect_tooling.runtime.shape import mapping_sequence
from di_effect_tooling.workflow.opportunity.decision import ProjectedFieldSpec
from di_effect_tooling.workflow.opportunity.decision import build_mapping_projection

# ============================================================================
# Public API
# ============================================================================


def build_report_payload(  # noqa: PLR0913
    source: Mapping[str, object],
    *,
    generated_at: object = None,
    static_fields: Optional[Mapping[str, object]] = None,
    str_fields: Sequence[str] = (),
    int_fields: Sequence[str] = (),
    float_fields: Sequence[str] = (),
    bool_fields: Sequence[str] = (),
    list_fields: Sequence[str] = (),
    mapping_fields: Sequence[str] = (),
    input_source: Optional[Mapping[str, object]] = None,
    input_static_fields: Optional[Mapping[str, object]] = None,
    input_str_fields: Sequence[str] = (),
    input_int_fields: Sequence[str] = (),
    input_float_fields: Sequence[str] = (),
    input_bool_fields: Sequence[str] = (),
    input_list_fields: Sequence[str] = (),
    input_mapping_fields: Sequence[str] = (),
) -> Dict[str, object]:
    """Build a generated-at report envelope with typed source/input projections."""
    payload: Dict[str, object] = {'generated_at': str(generated_at or utc_now())}
    payload.update(dict(source))
    payload.update(_project_named_fields(source, str_fields, 'str'))
    payload.update(_project_named_fields(source, int_fields, 'int'))
    payload.update(_project_named_fields(source, float_fields, 'float'))
    payload.update(_project_named_fields(source, bool_fields, 'bool'))
    payload.update(_project_named_fields(source, list_fields, 'list'))
    payload.update(_project_named_fields(source, mapping_fields, 'mapping'))
    payload.update(static_fields or {})
    if input_source is not None or input_static_fields:
        payload['inputs'] = _build_inputs_payload(
            input_source or {},
            static_fields=input_static_fields,
            str_fields=input_str_fields,
            int_fields=input_int_fields,
            float_fields=input_float_fields,
            bool_fields=input_bool_fields,
            list_fields=input_list_fields,
            mapping_fields=input_mapping_fields,
        )
    return payload


def build_windowed_report_payload(  # noqa: PLR0913
    source: Mapping[str, object],
    *,
    generated_at: object = None,
    static_fields: Optional[Mapping[str, object]] = None,
    str_fields: Sequence[str] = (),
    int_fields: Sequence[str] = (),
    float_fields: Sequence[str] = (),
    bool_fields: Sequence[str] = (),
    list_fields: Sequence[str] = (),
    mapping_fields: Sequence[str] = (),
    input_source: Optional[Mapping[str, object]] = None,
    input_static_fields: Optional[Mapping[str, object]] = None,
    input_str_fields: Sequence[str] = (),
    input_int_fields: Sequence[str] = (),
    input_float_fields: Sequence[str] = (),
    input_bool_fields: Sequence[str] = (),
    input_list_fields: Sequence[str] = (),
    input_mapping_fields: Sequence[str] = (),
) -> Dict[str, object]:
    """Build a report envelope that treats ``window_days`` as a first-class integer."""
    return build_report_payload(
        source,
        generated_at=generated_at,
        static_fields=static_fields,
        str_fields=str_fields,
        int_fields=('window_days', *tuple(int_fields)),
        float_fields=float_fields,
        bool_fields=bool_fields,
        list_fields=list_fields,
        mapping_fields=mapping_fields,
        input_source=input_source,
        input_static_fields=input_static_fields,
        input_str_fields=input_str_fields,
        input_int_fields=input_int_fields,
        input_float_fields=input_float_fields,
        input_bool_fields=input_bool_fields,
        input_list_fields=input_list_fields,
        input_mapping_fields=input_mapping_fields,
    )


def apply_stability_profile(
    opportunities: Iterable[Dict[str, object]],
    *,
    previous_payload: Mapping[str, object],
    item_key_resolver: Callable[[Mapping[str, object]], str],
    promotion_ready_resolver: Callable[[Mapping[str, object], int], bool],
    stability_field: str = 'stability_runs',
    promotion_ready_field: str = 'promotion_ready',
) -> None:
    """Apply stability-run counters and promotion readiness to current opportunities."""
    previous = _build_previous_item_map(previous_payload, item_key_resolver=item_key_resolver)
    for item in opportunities:
        key = item_key_resolver(item)
        previous_item = previous.get(key, {})
        stability_runs = _parse_int(previous_item.get(stability_field), 0) + 1
        item[stability_field] = stability_runs
        item[promotion_ready_field] = bool(promotion_ready_resolver(item, stability_runs))


def build_overlap_metrics(
    opportunities: Iterable[Mapping[str, object]],
    *,
    previous_payload: Mapping[str, object],
    item_key_resolver: Callable[[Mapping[str, object]], str],
) -> Dict[str, int]:
    """Build current/new/resolved/persistent overlap counts against a previous payload."""
    current_keys = _collect_keys(opportunities, item_key_resolver)
    previous_keys = _collect_keys(
        mapping_sequence(previous_payload.get('opportunities')), item_key_resolver
    )
    return {
        'current_count': len(current_keys),
        'new_count': len(current_keys - previous_keys),
        'resolved_count': len(previous_keys - current_keys),
        'persistent_count': len(current_keys & previous_keys),
    }


def count_field_occurrences(
    rows: Iterable[Mapping[str, object]],
    *,
    values_resolver: Callable[[Mapping[str, object]], Iterable[object]],
    defaults: Sequence[str] = (),
) -> Dict[str, int]:
    """Count field values once per row while preserving zero-count defaults."""
    counts: Dict[str, int] = {str(value): 0 for value in defaults}
    for row in rows:
        seen = {str(value) for value in values_resolver(row) if str(value)}
        for value in seen:
            counts[value] = counts.get(value, 0) + 1
    return dict(sorted(counts.items(), key=lambda item: item[0]))


def average_numeric_field(
    rows: Iterable[Mapping[str, object]],
    field_name: str,
    *,
    precision: int = 3,
) -> Optional[float]:
    """Return the rounded average for numeric non-bool values in one field."""
    values: List[float] = []
    for row in rows:
        value = row.get(field_name)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            continue
        values.append(float(value))
    if not values:
        return None
    return round(sum(values) / len(values), precision)


# ============================================================================
# Private Helpers
# ============================================================================


def _build_inputs_payload(
    source: Mapping[str, object],
    *,
    static_fields: Optional[Mapping[str, object]],
    str_fields: Sequence[str],
    int_fields: Sequence[str],
    float_fields: Sequence[str],
    bool_fields: Sequence[str],
    list_fields: Sequence[str],
    mapping_fields: Sequence[str],
) -> Dict[str, object]:
    payload: Dict[str, object] = dict(static_fields or {})
    payload.update(_project_named_fields(source, str_fields, 'str'))
    payload.update(_project_named_fields(source, int_fields, 'int'))
    payload.update(_project_named_fields(source, float_fields, 'float'))
    payload.update(_project_named_fields(source, bool_fields, 'bool'))
    payload.update(_project_named_fields(source, list_fields, 'list'))
    payload.update(_project_named_fields(source, mapping_fields, 'mapping'))
    return payload


def _project_named_fields(
    source: Mapping[str, object],
    names: Sequence[str],
    kind: str,
) -> Dict[str, object]:
    specs = tuple(ProjectedFieldSpec(name=name, kind=kind) for name in names)
    return build_mapping_projection(source, field_specs=specs)


def _build_previous_item_map(
    previous_payload: Mapping[str, object],
    *,
    item_key_resolver: Callable[[Mapping[str, object]], str],
) -> Dict[str, Mapping[str, object]]:
    result: Dict[str, Mapping[str, object]] = {}
    for row in mapping_sequence(previous_payload.get('opportunities')):
        key = item_key_resolver(row)
        if key:
            result[key] = row
    return result


def _collect_keys(
    rows: Iterable[Mapping[str, object]],
    item_key_resolver: Callable[[Mapping[str, object]], str],
) -> Set[str]:
    return {item_key_resolver(row) for row in rows if item_key_resolver(row)}


def _parse_int(value: object, default: int) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float, str, bytes, bytearray)):
        try:
            return int(value)
        except (OverflowError, TypeError, ValueError):
            return default
    return default
