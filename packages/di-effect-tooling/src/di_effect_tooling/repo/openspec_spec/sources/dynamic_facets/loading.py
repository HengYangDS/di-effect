"""OpenSpec dynamic-facet loading owner.

Responsibility: load, normalize, validate, and cache the tracked dynamic-facet registry.
Usage: import from capability-profile validation, routing normalization, taxonomy rendering, and
owner-focused tests.
Boundary: dynamic-facet policy loading and owner-local axis model declarations only; mapping
validation stays in the sibling owner module.
"""

# ============================================================================
# Imports
# ============================================================================

from functools import lru_cache
from pathlib import Path
from typing import Dict
from typing import List
from typing import Set
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.runtime.policy.loading import load_toml_policy_strict
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

OPENSPEC_DYNAMIC_FACETS_POLICY_ENV = 'DI_EFFECT_OPENSPEC_DYNAMIC_FACETS_POLICY_PATH'
OPENSPEC_DYNAMIC_FACETS_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/openspec_dynamic_facets.toml'
)
OPENSPEC_DYNAMIC_FACETS_POLICY_PATH = OPENSPEC_DYNAMIC_FACETS_POLICY_DEFAULT_PATH.as_posix()

# ============================================================================
# Public API
# ============================================================================


@frozen
class DynamicFacetAxis:
    """Tracked support metadata for one dynamic facet axis."""

    axis: str
    description: str
    values: Tuple[str, ...]


def load_dynamic_facet_catalog() -> Dict[str, DynamicFacetAxis]:
    """Return the tracked dynamic facet registry with axis descriptions."""
    return _load_axis_catalog()


def load_dynamic_facet_axes() -> Dict[str, Tuple[str, ...]]:
    """Return the tracked dynamic facet registry as `axis -> allowed values`."""
    return {axis: row.values for axis, row in load_dynamic_facet_catalog().items()}


# ============================================================================
# Private Helpers
# ============================================================================


@lru_cache(maxsize=1)
def _load_axis_catalog() -> Dict[str, DynamicFacetAxis]:
    """Load and cache dynamic facet axes from tracked policy."""
    from di_effect_tooling.repo.openspec_spec.sources.dynamic_facets.validation import (
        validate_dynamic_facet_axes,
    )

    payload = load_toml_policy_strict(
        env_key=OPENSPEC_DYNAMIC_FACETS_POLICY_ENV,
        default_rel=OPENSPEC_DYNAMIC_FACETS_POLICY_DEFAULT_PATH,
    )
    catalog = _normalize_axis_catalog(payload)
    axes = {axis: row.values for axis, row in catalog.items()}
    issues = validate_dynamic_facet_axes(axes)
    if issues:
        message = '; '.join(sorted(issues))
        raise ValueError(f'OpenSpec dynamic facet policy is invalid: {message}')
    return catalog


def _normalize_axis_catalog(payload: object) -> Dict[str, DynamicFacetAxis]:
    """Normalize the policy payload into `axis -> allowed values` mapping."""
    if not isinstance(payload, dict):
        raise TypeError('dynamic facet policy must be a TOML table')
    payload_mapping = mapping_or_empty(payload)
    raw_axes = payload_mapping.get('axes')
    if not isinstance(raw_axes, dict):
        raise TypeError('dynamic facet policy must define an [axes] table')
    catalog: Dict[str, DynamicFacetAxis] = {}
    for raw_axis, raw_spec in raw_axes.items():
        axis = _normalize_axis_name(raw_axis)
        if not isinstance(raw_spec, dict):
            message = f'dynamic facet axis `{axis}` must be a TOML table'
            raise TypeError(message)
        spec_mapping = mapping_or_empty(raw_spec)
        catalog[axis] = DynamicFacetAxis(
            axis=axis,
            description=_normalize_axis_description(
                axis,
                spec_mapping.get('description'),
            ),
            values=_normalize_axis_values(axis, raw_spec),
        )
    return catalog


def _normalize_axis_name(raw_axis: object) -> str:
    """Normalize one axis name from the policy payload."""
    if not isinstance(raw_axis, str):
        raise TypeError('dynamic facet axis names must be strings')
    axis = raw_axis.strip().lower()
    if not axis:
        raise ValueError('dynamic facet axis names must not be blank')
    return axis


def _normalize_axis_values(axis: str, raw_spec: object) -> Tuple[str, ...]:
    """Normalize one axis spec body into ordered unique values."""
    if not isinstance(raw_spec, dict):
        message = f'dynamic facet axis `{axis}` must be a TOML table'
        raise TypeError(message)
    spec_mapping = mapping_or_empty(raw_spec)
    raw_values = spec_mapping.get('values')
    if not isinstance(raw_values, list):
        message = f'dynamic facet axis `{axis}` must define list field `values`'
        raise TypeError(message)
    ordered: List[str] = []
    seen: Set[str] = set()
    for raw_value in raw_values:
        if not isinstance(raw_value, str):
            message = f'dynamic facet axis `{axis}` values must be strings'
            raise TypeError(message)
        value = raw_value.strip().lower()
        if value and value not in seen:
            ordered.append(value)
            seen.add(value)
    if not ordered:
        message = f'dynamic facet axis `{axis}` must declare at least one allowed value'
        raise ValueError(message)
    return tuple(ordered)


def _normalize_axis_description(axis: str, raw_description: object) -> str:
    """Normalize one axis description from the policy payload."""
    if not isinstance(raw_description, str):
        msg = f'dynamic facet axis `{axis}` must define string field `description`'
        raise TypeError(msg)
    description = raw_description.strip()
    if not description:
        msg = f'dynamic facet axis `{axis}` must define nonblank field `description`'
        raise ValueError(msg)
    return description
