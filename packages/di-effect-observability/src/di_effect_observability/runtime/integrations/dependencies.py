"""Observability integration optional-dependency resolution.

Responsibility: build optional dependency probes from canonical observability descriptors.
Usage: import from observability plugins and focused dependency tests.
Boundary: lazy dependency probing only; no telemetry or metrics SDK imports.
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
from di_effect_observability.runtime.integrations.registry import dependency_descriptor
from di_effect_observability.runtime.integrations.registry import dependency_ids

# ============================================================================
# Public API
# ============================================================================


def observability_dependency_probe(dependency: str) -> OptionalDependencyProbe:
    """Return the dependency probe facts for one observability dependency."""
    dependency_key = dependency_descriptor(dependency).dependency_id
    return _OBSERVABILITY_DEPENDENCIES[dependency_key]


def observability_optional_dependency(dependency: str) -> OptionalDependency:
    """Return the lazy optional dependency probe for one observability dependency."""
    return observability_dependency_probe(dependency).optional_dependency


def observability_dependency_available(
    dependency: str,
    override: Optional[bool] = None,
) -> bool:
    """Return whether one observability optional dependency is available."""
    return optional_available(observability_optional_dependency(dependency), override)


def require_observability_dependency(
    dependency: str,
    *,
    feature: Optional[str] = None,
    label: Optional[str] = None,
    module: Optional[object] = None,
) -> DynamicValue:
    """Resolve one observability optional dependency with normalized errors."""
    descriptor = dependency_descriptor(dependency)
    return require_optional(
        observability_optional_dependency(descriptor.dependency_id),
        feature=feature or descriptor.dependency_id,
        label=label or descriptor.dependency_id,
        module=module,
    )


# ============================================================================
# Module State
# ============================================================================

_OBSERVABILITY_DEPENDENCIES = build_optional_dependency_probe_mapping_from_records(
    dependency_descriptor(dependency) for dependency in dependency_ids()
)
