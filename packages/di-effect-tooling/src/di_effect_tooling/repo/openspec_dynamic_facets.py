"""OpenSpec dynamic facet registry and metadata helpers.

Responsibility: Load the tracked dynamic facet registry and parse proposal facet metadata.
Usage: Import from OpenSpec routing, validation, and reporting helpers.
Boundary: Local TOML parsing only; no subprocess or network access.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Set
from typing import Tuple
from typing import cast

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.policy_loader import load_toml_policy_strict

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DynamicFacetAxis',
    'OPENSPEC_DYNAMIC_FACETS_POLICY_DEFAULT_PATH',
    'OPENSPEC_DYNAMIC_FACETS_POLICY_ENV',
    'OPENSPEC_DYNAMIC_FACETS_POLICY_PATH',
    'load_dynamic_facet_catalog',
    'load_dynamic_facet_axes',
    'parse_dynamic_facet_metadata',
    'validate_dynamic_facet_axes',
    'validate_dynamic_facet_mapping',
]

# ============================================================================
# Types and Constants
# ============================================================================

OPENSPEC_DYNAMIC_FACETS_POLICY_ENV = 'DI_EFFECT_OPENSPEC_DYNAMIC_FACETS_POLICY_PATH'
OPENSPEC_DYNAMIC_FACETS_POLICY_DEFAULT_PATH = Path(
    '.config/tooling/repo/openspec_dynamic_facets.toml'
)
OPENSPEC_DYNAMIC_FACETS_POLICY_PATH = OPENSPEC_DYNAMIC_FACETS_POLICY_DEFAULT_PATH.as_posix()
_FACET_METADATA_RE = re.compile(
    r'facet:(?P<axis>[a-z0-9][a-z0-9-]*)\s*=\s*(?P<values>[^;]+?)(?:\s*;|$)',
    re.IGNORECASE,
)
_REQUIRED_AXES = ('lifecycle', 'surface', 'execution', 'consumer', 'authority')
_FORBIDDEN_SURFACE_VALUES = frozenset({'docker', 'container', 'host', 'local'})
_FORBIDDEN_EXECUTION_VALUES = frozenset({'cli', 'mcp', 'skills', 'docs', 'schema'})


@frozen
class DynamicFacetAxis:
    """Tracked support metadata for one dynamic facet axis.

    Attributes:
        axis (str): Canonical facet-axis identifier.
        description (str): Human-readable summary for the axis.
        values (Tuple[str, ...]): Allowed normalized values for the axis.
    """

    axis: str
    description: str
    values: Tuple[str, ...]


# ============================================================================
# Public API
# ============================================================================


def load_dynamic_facet_catalog() -> Dict[str, DynamicFacetAxis]:
    """Return the tracked dynamic facet registry with axis descriptions.

    Returns:
        Dict[str, DynamicFacetAxis]: Computed result.
    """
    return _load_axis_catalog()


def load_dynamic_facet_axes() -> Dict[str, Tuple[str, ...]]:
    """Return the tracked dynamic facet registry as `axis -> allowed values`.

    Returns:
        Dict[str, Tuple[str, ...]]: Computed result.
    """
    return {axis: row.values for axis, row in load_dynamic_facet_catalog().items()}


def parse_dynamic_facet_metadata(metadata: str) -> Dict[str, Tuple[str, ...]]:
    """Parse optional proposal dynamic facet metadata from one bullet.

    Args:
        metadata (str): Value for `metadata`.

    Returns:
        Dict[str, Tuple[str, ...]]: Computed result.
    """
    mapping: Dict[str, List[str]] = {}
    for match in _FACET_METADATA_RE.finditer(str(metadata or '')):
        axis = str(match.group('axis') or '').strip().lower()
        if not axis:
            continue
        values = _split_facet_values(match.group('values'))
        if not values:
            continue
        bucket = mapping.setdefault(axis, [])
        for value in values:
            if value not in bucket:
                bucket.append(value)
    return {axis: tuple(values) for axis, values in mapping.items()}


def validate_dynamic_facet_mapping(
    mapping: Mapping[str, Iterable[str]],
    *,
    axes: Optional[Mapping[str, Tuple[str, ...]]] = None,
) -> List[str]:
    """Validate one parsed facet mapping against the tracked registry.

    Args:
        mapping (Mapping[str, Iterable[str]]): Value for `mapping`.
        axes (Optional[Mapping[str, Tuple[str, ...]]]): Value for `axes`.

    Returns:
        List[str]: Computed result.
    """
    registry = dict(axes or load_dynamic_facet_axes())
    issues: List[str] = []
    for raw_axis, raw_values in mapping.items():
        axis = str(raw_axis or '').strip().lower()
        allowed = registry.get(axis)
        if allowed is None:
            issues.append(
                'unknown dynamic facet axis `{0}` (allowed: {1})'.format(
                    axis,
                    ', '.join(sorted(registry)),
                )
            )
            continue
        allowed_values = set(allowed)
        for raw_value in raw_values:
            value = str(raw_value or '').strip().lower()
            if value and value not in allowed_values:
                issues.append(
                    'unknown dynamic facet value `{0}` for axis `{1}` (allowed: {2})'.format(
                        value,
                        axis,
                        ', '.join(allowed),
                    )
                )
    return issues


def validate_dynamic_facet_axes(
    axes: Mapping[str, Tuple[str, ...]],
) -> List[str]:
    """Validate the tracked axis registry for orthogonality and completeness.

    Args:
        axes (Mapping[str, Tuple[str, ...]]): Value for `axes`.

    Returns:
        List[str]: Computed result.
    """
    registry = {str(axis).strip().lower(): tuple(values) for axis, values in axes.items()}
    issues: List[str] = []
    for axis in _REQUIRED_AXES:
        if axis not in registry:
            issues.append(f'dynamic facet policy missing required axis `{axis}`')
    surface_values = set(registry.get('surface', ()))
    for value in sorted(surface_values & _FORBIDDEN_SURFACE_VALUES):
        issues.append(f'dynamic facet axis `surface` must not use execution token `{value}`')
    execution_values = set(registry.get('execution', ()))
    for value in sorted(execution_values & _FORBIDDEN_EXECUTION_VALUES):
        issues.append(
            f'dynamic facet axis `execution` must not use semantic surface token `{value}`'
        )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _load_axis_catalog() -> Dict[str, DynamicFacetAxis]:
    """Load and cache dynamic facet axes from tracked policy.

    Returns:
        Dict[str, DynamicFacetAxis]: Computed result.

    Raises:
        ValueError: Raised when validation or execution fails.
    """
    global _DYNAMIC_FACET_CATALOG  # noqa: PLW0603
    if _DYNAMIC_FACET_CATALOG:
        return dict(_DYNAMIC_FACET_CATALOG)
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
    _DYNAMIC_FACET_CATALOG = catalog
    return dict(_DYNAMIC_FACET_CATALOG)


def _normalize_axis_catalog(payload: object) -> Dict[str, DynamicFacetAxis]:
    """Normalize the policy payload into `axis -> allowed values` mapping.

    Args:
        payload (object): Value for `payload`.

    Returns:
        Dict[str, DynamicFacetAxis]: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
    """
    if not isinstance(payload, dict):
        raise TypeError('dynamic facet policy must be a TOML table')
    payload_mapping = cast(Dict[str, object], payload)
    raw_axes = payload_mapping.get('axes')
    if not isinstance(raw_axes, dict):
        raise TypeError('dynamic facet policy must define an [axes] table')
    catalog: Dict[str, DynamicFacetAxis] = {}
    for raw_axis, raw_spec in raw_axes.items():
        axis = _normalize_axis_name(raw_axis)
        if not isinstance(raw_spec, dict):
            message = 'dynamic facet axis `{0}` must be a TOML table'.format(axis)
            raise TypeError(message)
        spec_mapping = cast(Dict[str, object], raw_spec)
        catalog[axis] = DynamicFacetAxis(
            axis=axis,
            description=_normalize_axis_description(
                axis,
                spec_mapping.get('description'),
            ),
            values=_normalize_axis_values(axis, spec_mapping),
        )
    return catalog


def _normalize_axis_name(raw_axis: object) -> str:
    """Normalize one axis name from the policy payload.

    Args:
        raw_axis (object): Value for `raw_axis`.

    Returns:
        str: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
        ValueError: Raised when validation or execution fails.
    """
    if not isinstance(raw_axis, str):
        raise TypeError('dynamic facet axis names must be strings')
    axis = raw_axis.strip().lower()
    if not axis:
        raise ValueError('dynamic facet axis names must not be blank')
    return axis


def _normalize_axis_values(axis: str, raw_spec: object) -> Tuple[str, ...]:
    """Normalize one axis spec body into ordered unique values.

    Args:
        axis (str): Value for `axis`.
        raw_spec (object): Value for `raw_spec`.

    Returns:
        Tuple[str, ...]: Computed result.

    Raises:
        TypeError: Raised when validation or execution fails.
        ValueError: Raised when validation or execution fails.
    """
    if not isinstance(raw_spec, dict):
        message = 'dynamic facet axis `{0}` must be a TOML table'.format(axis)
        raise TypeError(message)
    raw_values = cast(Dict[str, object], raw_spec).get('values')
    if not isinstance(raw_values, list):
        message = 'dynamic facet axis `{0}` must define list field `values`'.format(axis)
        raise TypeError(message)
    ordered: List[str] = []
    seen: Set[str] = set()
    for raw_value in raw_values:
        if not isinstance(raw_value, str):
            message = 'dynamic facet axis `{0}` values must be strings'.format(axis)
            raise TypeError(message)
        value = raw_value.strip().lower()
        if value and value not in seen:
            ordered.append(value)
            seen.add(value)
    if not ordered:
        message = 'dynamic facet axis `{0}` must declare at least one allowed value'.format(axis)
        raise ValueError(message)
    return tuple(ordered)


def _normalize_axis_description(axis: str, raw_description: object) -> str:
    """Normalize one axis description from the policy payload.

    Args:
        axis (str): Value for `axis`.
        raw_description (object): Value for `raw_description`.

    Returns:
        str: Computed result.

    Raises:
        TypeError: If `raw_description` is not a string.
        ValueError: If `raw_description` is blank after trimming.
    """
    if not isinstance(raw_description, str):
        msg = 'dynamic facet axis `{0}` must define string field `description`'.format(axis)
        raise TypeError(msg)
    description = raw_description.strip()
    if not description:
        msg = 'dynamic facet axis `{0}` must define nonblank field `description`'.format(axis)
        raise ValueError(msg)
    return description


def _split_facet_values(raw: str) -> Tuple[str, ...]:
    """Split one metadata value string into ordered unique tokens.

    Args:
        raw (str): Value for `raw`.

    Returns:
        Tuple[str, ...]: Computed result.
    """
    ordered: List[str] = []
    seen: Set[str] = set()
    for token in str(raw or '').split(','):
        value = token.strip().lower()
        if value and value not in seen:
            ordered.append(value)
            seen.add(value)
    return tuple(ordered)


# ============================================================================
# Module State
# ============================================================================

_DYNAMIC_FACET_CATALOG = {}  # type: Dict[str, DynamicFacetAxis]
