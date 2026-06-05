"""OpenSpec dynamic-facet loading owner.

Responsibility: load, normalize, validate, and cache the tracked dynamic-facet registry.
Usage: import from capability-profile validation, proposal-contract validation, routing
normalization, taxonomy rendering, and owner-focused tests.
Boundary: dynamic-facet policy loading and owner-local axis model declarations only; mapping
validation stays in the sibling owner module.
"""

# ============================================================================
# Imports
# ============================================================================

from functools import lru_cache
from pathlib import Path

from attrs import frozen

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
    values: tuple[str, ...]


@frozen
class DynamicFacetCoveragePolicy:
    """Tracked coverage requirements for dynamic facet declarations."""

    required_axes: tuple[str, ...]
    authority_axis_groups: tuple[tuple[str, ...], ...]


def load_dynamic_facet_catalog() -> dict[str, DynamicFacetAxis]:
    """Return the tracked dynamic facet registry with axis descriptions."""
    return _load_axis_catalog()


def load_dynamic_facet_axes() -> dict[str, tuple[str, ...]]:
    """Return the tracked dynamic facet registry as `axis -> allowed values`."""
    return {axis: row.values for axis, row in load_dynamic_facet_catalog().items()}


def load_dynamic_facet_coverage_policy() -> DynamicFacetCoveragePolicy:
    """Return the tracked dynamic facet coverage policy."""
    return _load_coverage_policy()


# ============================================================================
# Private Helpers
# ============================================================================


@lru_cache(maxsize=1)
def _load_axis_catalog() -> dict[str, DynamicFacetAxis]:
    catalog, _coverage_policy = _load_validated_policy_parts()
    return catalog


@lru_cache(maxsize=1)
def _load_coverage_policy() -> DynamicFacetCoveragePolicy:
    _catalog, coverage_policy = _load_validated_policy_parts()
    return coverage_policy


def _load_validated_policy_parts() -> tuple[
    dict[str, DynamicFacetAxis],
    DynamicFacetCoveragePolicy,
]:
    from di_effect_tooling.repo.openspec_spec.sources.dynamic_facets.validation import (
        validate_dynamic_facet_axes,
    )

    payload = load_toml_policy_strict(
        env_key=OPENSPEC_DYNAMIC_FACETS_POLICY_ENV,
        default_rel=OPENSPEC_DYNAMIC_FACETS_POLICY_DEFAULT_PATH,
    )
    catalog = _normalize_axis_catalog(payload)
    coverage_policy = _normalize_coverage_policy(payload)
    axes = {axis: row.values for axis, row in catalog.items()}
    issues = validate_dynamic_facet_axes(
        axes,
        required_coverage_axes=coverage_policy.required_axes,
        authority_axis_groups=coverage_policy.authority_axis_groups,
    )
    if issues:
        message = '; '.join(sorted(issues))
        raise ValueError(f'OpenSpec dynamic facet policy is invalid: {message}')
    return catalog, coverage_policy


def _normalize_axis_catalog(payload: object) -> dict[str, DynamicFacetAxis]:
    if not isinstance(payload, dict):
        raise TypeError('dynamic facet policy must be a TOML table')
    payload_mapping = mapping_or_empty(payload)
    raw_axes = payload_mapping.get('axes')
    if not isinstance(raw_axes, dict):
        raise TypeError('dynamic facet policy must define an [axes] table')
    catalog: dict[str, DynamicFacetAxis] = {}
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


def _normalize_coverage_policy(payload: object) -> DynamicFacetCoveragePolicy:
    if not isinstance(payload, dict):
        raise TypeError('dynamic facet policy must be a TOML table')
    payload_mapping = mapping_or_empty(payload)
    raw_coverage = payload_mapping.get('coverage')
    if not isinstance(raw_coverage, dict):
        raise TypeError('dynamic facet policy must define a [coverage] table')
    coverage_mapping = mapping_or_empty(raw_coverage)
    return DynamicFacetCoveragePolicy(
        required_axes=_normalize_axis_name_tuple(
            coverage_mapping.get('required_axes'),
            label='dynamic facet coverage required_axes',
        ),
        authority_axis_groups=_normalize_axis_name_groups(
            coverage_mapping.get('authority_axis_groups'),
            label='dynamic facet coverage authority_axis_groups',
        ),
    )


def _normalize_axis_name(raw_axis: object) -> str:
    if not isinstance(raw_axis, str):
        raise TypeError('dynamic facet axis names must be strings')
    axis = raw_axis.strip().lower()
    if not axis:
        raise ValueError('dynamic facet axis names must not be blank')
    return axis


def _normalize_axis_name_tuple(raw_axes: object, *, label: str) -> tuple[str, ...]:
    if not isinstance(raw_axes, list):
        raise TypeError(f'{label} must be a list')
    ordered: list[str] = []
    seen: set[str] = set()
    for raw_axis in raw_axes:
        axis = _normalize_axis_name(raw_axis)
        if axis not in seen:
            ordered.append(axis)
            seen.add(axis)
    if not ordered:
        raise ValueError(f'{label} must declare at least one axis')
    return tuple(ordered)


def _normalize_axis_name_groups(
    raw_groups: object,
    *,
    label: str,
) -> tuple[tuple[str, ...], ...]:
    if not isinstance(raw_groups, list):
        raise TypeError(f'{label} must be a list')
    groups: list[tuple[str, ...]] = []
    for index, raw_group in enumerate(raw_groups, start=1):
        group = _normalize_axis_name_tuple(
            raw_group,
            label=f'{label}[{index}]',
        )
        if group not in groups:
            groups.append(group)
    if not groups:
        raise ValueError(f'{label} must declare at least one axis group')
    return tuple(groups)


def _normalize_axis_values(axis: str, raw_spec: object) -> tuple[str, ...]:
    if not isinstance(raw_spec, dict):
        message = f'dynamic facet axis `{axis}` must be a TOML table'
        raise TypeError(message)
    spec_mapping = mapping_or_empty(raw_spec)
    raw_values = spec_mapping.get('values')
    if not isinstance(raw_values, list):
        message = f'dynamic facet axis `{axis}` must define list field `values`'
        raise TypeError(message)
    ordered: list[str] = []
    seen: set[str] = set()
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
    if not isinstance(raw_description, str):
        msg = f'dynamic facet axis `{axis}` must define string field `description`'
        raise TypeError(msg)
    description = raw_description.strip()
    if not description:
        msg = f'dynamic facet axis `{axis}` must define nonblank field `description`'
        raise ValueError(msg)
    return description
