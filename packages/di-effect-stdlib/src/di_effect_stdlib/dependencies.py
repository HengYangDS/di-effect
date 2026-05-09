"""Stdlib optional-dependency resolution.

Responsibility: build optional dependency probes from canonical stdlib descriptors.
Usage: import from stdlib utility modules and focused dependency tests.
Boundary: lazy dependency probing only; no optional backend imports.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.optional.core import OptionalDependency
from di_effect_core.optional.core import optional_available
from di_effect_core.optional.core import require_optional
from di_effect_core.optional.dependencies import OptionalDependencyProbe
from di_effect_core.optional.dependencies import (
    build_optional_dependency_probe_mapping_from_records,
)
from di_effect_stdlib.registry import dependency_descriptor
from di_effect_stdlib.registry import dependency_ids

# ============================================================================
# Public API
# ============================================================================


def stdlib_dependency_probe(dependency: str) -> OptionalDependencyProbe:
    """Return the dependency probe facts for one stdlib optional dependency."""
    dependency_key = dependency_descriptor(dependency).dependency_id
    return _STDLIB_DEPENDENCIES[dependency_key]


def stdlib_optional_dependency(dependency: str) -> OptionalDependency:
    """Return the lazy optional dependency probe for one stdlib optional dependency."""
    return stdlib_dependency_probe(dependency).optional_dependency


def stdlib_dependency_available(dependency: str, override: Optional[bool] = None) -> bool:
    """Return whether one stdlib optional dependency is available."""
    return optional_available(stdlib_optional_dependency(dependency), override)


def require_stdlib_dependency(
    dependency: str,
    *,
    feature: Optional[str] = None,
    label: Optional[str] = None,
    module: Optional[object] = None,
) -> DynamicValue:
    """Resolve one stdlib optional dependency with normalized errors."""
    descriptor = dependency_descriptor(dependency)
    return require_optional(
        stdlib_optional_dependency(descriptor.dependency_id),
        feature=feature or descriptor.dependency_id,
        label=label or descriptor.dependency_id,
        module=module,
    )


# ============================================================================
# Module State
# ============================================================================

_STDLIB_DEPENDENCIES = build_optional_dependency_probe_mapping_from_records(
    dependency_descriptor(dependency) for dependency in dependency_ids()
)
