"""OpenSpec dynamic-facet validation helpers.

Responsibility: validate parsed dynamic-facet mappings and the tracked axis registry.
Usage: import from capability-profile, routing, and proposal-contract validation flows.
Boundary: validation only; registry loading and metadata parsing stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping

from .loading import load_dynamic_facet_axes

# ============================================================================
# Types and Constants
# ============================================================================

_REQUIRED_REGISTRY_AXES = ('lifecycle', 'surface', 'execution', 'consumer', 'authority')
_FORBIDDEN_SURFACE_VALUES = frozenset({'docker', 'container', 'host', 'local'})
_FORBIDDEN_EXECUTION_VALUES = frozenset({'cli', 'mcp', 'skills', 'docs', 'schema'})

# ============================================================================
# Public API
# ============================================================================


def validate_dynamic_facet_mapping(
    mapping: Mapping[str, Iterable[str]],
    *,
    axes: Mapping[str, tuple[str, ...]] | None = None,
) -> list[str]:
    """Validate one parsed facet mapping against the tracked registry."""
    registry = dict(axes or load_dynamic_facet_axes())
    issues: list[str] = []
    for raw_axis, raw_values in mapping.items():
        axis = str(raw_axis or '').strip().lower()
        allowed = registry.get(axis)
        if allowed is None:
            issues.append(
                'unknown dynamic facet axis `{}` (allowed: {})'.format(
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
                    'unknown dynamic facet value `{}` for axis `{}` (allowed: {})'.format(
                        value,
                        axis,
                        ', '.join(allowed),
                    )
                )
    return issues


def validate_dynamic_facet_axes(
    axes: Mapping[str, tuple[str, ...]],
    *,
    required_coverage_axes: Iterable[str] = (),
    authority_axis_groups: Iterable[Iterable[str]] = (),
) -> list[str]:
    """Validate the tracked axis registry for orthogonality and completeness."""
    registry = {str(axis).strip().lower(): tuple(values) for axis, values in axes.items()}
    issues: list[str] = []
    for axis in _REQUIRED_REGISTRY_AXES:
        if axis not in registry:
            issues.append(f'dynamic facet policy missing required axis `{axis}`')
    issues.extend(
        _validate_coverage_axes(
            registry,
            required_coverage_axes=required_coverage_axes,
            authority_axis_groups=authority_axis_groups,
        )
    )
    surface_values = set(registry.get('surface', ()))
    for value in sorted(surface_values & _FORBIDDEN_SURFACE_VALUES):
        issues.append(f'dynamic facet axis `surface` must not use execution token `{value}`')
    execution_values = set(registry.get('execution', ()))
    for value in sorted(execution_values & _FORBIDDEN_EXECUTION_VALUES):
        issues.append(
            f'dynamic facet axis `execution` must not use semantic surface token `{value}`'
        )
    return issues


def validate_dynamic_facet_coverage_axes(
    declared_axes: Iterable[str],
    *,
    required_coverage_axes: Iterable[str],
    authority_axis_groups: Iterable[Iterable[str]],
) -> list[str]:
    """Validate declared facet-axis coverage against the tracked coverage policy."""
    declared = {_normalize_axis_for_validation(axis) for axis in declared_axes}
    issues: list[str] = []
    for axis in required_coverage_axes:
        normalized = _normalize_axis_for_validation(axis)
        if normalized not in declared:
            issues.append(f'required coverage axis `{normalized}`')
    for group in authority_axis_groups:
        normalized_group = tuple(_normalize_axis_for_validation(axis) for axis in group)
        if declared.isdisjoint(normalized_group):
            issues.append(f'one authority coverage axis from: {", ".join(normalized_group)}')
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_coverage_axes(
    registry: Mapping[str, tuple[str, ...]],
    *,
    required_coverage_axes: Iterable[str],
    authority_axis_groups: Iterable[Iterable[str]],
) -> list[str]:
    issues: list[str] = []
    seen_required: set[str] = set()
    for raw_axis in required_coverage_axes:
        axis = _normalize_axis_for_validation(raw_axis)
        if not axis:
            issues.append('dynamic facet coverage required axis must not be blank')
            continue
        if axis in seen_required:
            issues.append(f'dynamic facet coverage required axis `{axis}` is duplicated')
            continue
        seen_required.add(axis)
        if axis not in registry:
            issues.append(f'dynamic facet coverage required axis `{axis}` is not declared in axes')
    seen_groups: set[tuple[str, ...]] = set()
    for index, raw_group in enumerate(authority_axis_groups, start=1):
        group = tuple(_normalize_axis_for_validation(axis) for axis in raw_group)
        if not group or any(not axis for axis in group):
            issues.append(
                f'dynamic facet coverage authority axis group {index} must declare nonblank axes'
            )
            continue
        if group in seen_groups:
            issues.append(f'dynamic facet coverage authority axis group {index} is duplicated')
            continue
        seen_groups.add(group)
        for axis in group:
            if axis not in registry:
                issues.append(
                    f'dynamic facet coverage authority axis group {index} uses unknown axis `{axis}`'
                )
    return issues


def _normalize_axis_for_validation(raw_axis: object) -> str:
    return str(raw_axis or '').strip().lower()
