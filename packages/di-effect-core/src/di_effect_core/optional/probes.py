"""Core optional feature probe resolution.

Responsibility: build optional dependency probes from canonical core feature descriptors.
Usage: import from core runtime, graph, docs helpers, and focused dependency tests.
Boundary: lazy dependency probing only; no optional backend imports.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional

from di_effect_core.optional.core import OptionalDependency
from di_effect_core.optional.core import optional_available
from di_effect_core.optional.core import require_optional
from di_effect_core.optional.dependencies import OptionalDependencyProbe
from di_effect_core.optional.dependencies import build_optional_dependency_probe_mapping
from di_effect_core.optional.registry import dependency_descriptor
from di_effect_core.optional.registry import dependency_ids

# ============================================================================
# Public API
# ============================================================================


def core_dependency_probe(dependency: str) -> OptionalDependencyProbe:
    """Return the dependency probe facts for one core optional dependency."""
    dependency_key = dependency_descriptor(dependency).dependency_id
    return _CORE_OPTIONAL_DEPENDENCIES[dependency_key]


def core_optional_dependency(dependency: str) -> OptionalDependency:
    """Return the lazy optional dependency probe for one core optional dependency."""
    return core_dependency_probe(dependency).optional_dependency


def core_dependency_available(dependency: str, override: Optional[bool] = None) -> bool:
    """Return whether one core optional dependency is available."""
    return optional_available(core_optional_dependency(dependency), override)


def require_core_dependency(
    dependency: str,
    *,
    feature: Optional[str] = None,
    label: Optional[str] = None,
    module: Optional[object] = None,
) -> object:
    """Resolve one core optional dependency with normalized errors."""
    descriptor = dependency_descriptor(dependency)
    return require_optional(
        core_optional_dependency(descriptor.dependency_id),
        feature=feature or descriptor.dependency_id,
        label=label or descriptor.dependency_id,
        module=module,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _build_core_optional_dependencies() -> Mapping[str, OptionalDependencyProbe]:
    """Return lazy optional dependency probes keyed by canonical dependency id."""
    return build_optional_dependency_probe_mapping(
        (dependency, descriptor.package)
        for dependency, descriptor in (
            (dependency, dependency_descriptor(dependency)) for dependency in dependency_ids()
        )
    )


# ============================================================================
# Module State
# ============================================================================

_CORE_OPTIONAL_DEPENDENCIES = _build_core_optional_dependencies()
