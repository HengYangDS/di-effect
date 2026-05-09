"""OpenSpec dynamic-facet validation helpers.

Responsibility: validate parsed dynamic-facet mappings and the tracked axis registry.
Usage: import from capability-profile, routing, and proposal-contract validation flows.
Boundary: validation only; registry loading and metadata parsing stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple

from .loading import load_dynamic_facet_axes

# ============================================================================
# Types and Constants
# ============================================================================

_REQUIRED_AXES = ('lifecycle', 'surface', 'execution', 'consumer', 'authority')
_FORBIDDEN_SURFACE_VALUES = frozenset({'docker', 'container', 'host', 'local'})
_FORBIDDEN_EXECUTION_VALUES = frozenset({'cli', 'mcp', 'skills', 'docs', 'schema'})

# ============================================================================
# Public API
# ============================================================================


def validate_dynamic_facet_mapping(
    mapping: Mapping[str, Iterable[str]],
    *,
    axes: Optional[Mapping[str, Tuple[str, ...]]] = None,
) -> List[str]:
    """Validate one parsed facet mapping against the tracked registry."""
    registry = dict(axes or load_dynamic_facet_axes())
    issues: List[str] = []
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
    axes: Mapping[str, Tuple[str, ...]],
) -> List[str]:
    """Validate the tracked axis registry for orthogonality and completeness."""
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
