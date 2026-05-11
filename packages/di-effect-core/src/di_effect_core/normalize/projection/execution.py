"""Declarative mapping projection execution.

Responsibility: apply projection field specs to mapping payloads.
Usage: import when transforming raw read-model dictionaries into normalized payloads.
Boundary: pure in-memory projection only; no domain semantics, IO, or mutation policy.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import MutableMapping
from typing import Optional
from typing import cast

from di_effect_core.normalize.projection.mapping import mapping_list
from di_effect_core.normalize.projection.model import MISSING
from di_effect_core.normalize.projection.model import ProjectionField

# ============================================================================
# Public API
# ============================================================================


def project_mapping(
    source: Mapping[str, object],
    fields: Iterable[ProjectionField],
    *,
    fixed: Optional[Mapping[str, object]] = None,
    omit_empty: bool = False,
) -> Dict[str, object]:
    """Project one mapping into a normalized payload."""
    payload = dict(fixed or {})
    for field in fields:
        raw_value = _field_raw_value(source, field)
        if raw_value is MISSING:
            continue
        value = field.normalizer(raw_value)
        if (omit_empty or field.omit_empty) and projection_empty(value):
            continue
        payload[field.key] = value
    return payload


def project_mapping_list(
    values: object,
    fields: Iterable[ProjectionField],
    *,
    fixed: Optional[Mapping[str, object]] = None,
    omit_empty: bool = False,
    skip_empty_inputs: bool = True,
) -> List[Dict[str, object]]:
    """Project mapping rows into normalized payloads through one field spec set."""
    rows: List[Dict[str, object]] = []
    field_specs = tuple(fields)
    for source in mapping_list(values):
        if skip_empty_inputs and not source:
            continue
        rows.append(
            project_mapping(
                source,
                field_specs,
                fixed=fixed,
                omit_empty=omit_empty,
            )
        )
    return rows


def apply_projection(
    target: MutableMapping[str, object],
    source: Mapping[str, object],
    fields: Iterable[ProjectionField],
    *,
    omit_empty: bool = False,
) -> MutableMapping[str, object]:
    """Apply projected fields to one mutable mapping and return it."""
    target.update(project_mapping(source, fields, omit_empty=omit_empty))
    return target


def projection_empty(value: object) -> bool:
    """Return whether a projected value should count as empty."""
    if value is None:
        return True
    if isinstance(value, str):
        return not bool(value.strip())
    if isinstance(value, (bytes, bytearray, list, tuple, set, dict)):
        return not bool(value)
    return False


# ============================================================================
# Private Helpers
# ============================================================================


def _field_raw_value(source: Mapping[str, object], field: ProjectionField) -> object:
    selected = _select_source_value(source, field)
    if selected is not MISSING:
        return selected
    return field.default


def _select_source_value(source: Mapping[str, object], field: ProjectionField) -> object:
    selector = field.source
    if selector is MISSING or selector is None:
        return source.get(field.key) if field.key in source else MISSING
    if callable(selector):
        selector_fn = cast(Callable[[Mapping[str, object]], object], selector)
        return selector_fn(source)
    for key in _source_keys(selector):
        if key in source:
            return source.get(key)
    return MISSING


def _source_keys(source: object) -> Iterable[str]:
    if isinstance(source, str):
        return (source,)
    if not isinstance(source, Iterable):
        return (str(source),)
    try:
        return tuple(str(item) for item in source)
    except TypeError:
        return (str(source),)
