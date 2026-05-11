"""CLI presentation optional-dependency resolution.

Responsibility: build optional dependency probes from canonical presentation descriptors.
Usage: import from console helpers and focused dependency tests.
Boundary: lazy dependency probing only; no rich or tqdm imports.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_cli.presentation.registry import dependency_descriptor
from di_effect_cli.presentation.registry import dependency_ids
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.optional.core import OptionalDependency
from di_effect_core.optional.core import optional_available
from di_effect_core.optional.core import require_optional
from di_effect_core.optional.dependencies import OptionalDependencyProbe
from di_effect_core.optional.dependencies import (
    build_optional_dependency_probe_mapping_from_records,
)

# ============================================================================
# Public API
# ============================================================================


def presentation_dependency_probe(dependency: str) -> OptionalDependencyProbe:
    """Return the dependency probe facts for one CLI presentation dependency."""
    dependency_key = dependency_descriptor(dependency).dependency_id
    return _PRESENTATION_DEPENDENCIES[dependency_key]


def presentation_optional_dependency(dependency: str) -> OptionalDependency:
    """Return the lazy optional dependency probe for one CLI presentation dependency."""
    return presentation_dependency_probe(dependency).optional_dependency


def presentation_dependency_available(dependency: str, override: Optional[bool] = None) -> bool:
    """Return whether one CLI presentation optional dependency is available."""
    return optional_available(presentation_optional_dependency(dependency), override)


def require_presentation_dependency(
    dependency: str,
    *,
    feature: Optional[str] = None,
    label: Optional[str] = None,
    module: Optional[object] = None,
) -> DynamicValue:
    """Resolve one CLI presentation optional dependency with normalized errors."""
    descriptor = dependency_descriptor(dependency)
    return require_optional(
        presentation_optional_dependency(descriptor.dependency_id),
        feature=feature or descriptor.dependency_id,
        label=label or descriptor.dependency_id,
        module=module,
    )


# ============================================================================
# Module State
# ============================================================================

_PRESENTATION_DEPENDENCIES = build_optional_dependency_probe_mapping_from_records(
    dependency_descriptor(dependency) for dependency in dependency_ids()
)
