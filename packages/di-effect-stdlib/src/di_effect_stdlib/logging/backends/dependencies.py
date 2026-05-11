"""Stdlib logging optional-dependency resolution.

Responsibility: build optional dependency probes from canonical logging dependency descriptors.
Usage: import from logging core/output modules and focused dependency tests.
Boundary: lazy dependency probing only; no structlog or rich imports.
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
from di_effect_stdlib.logging.backends.registry import dependency_descriptor
from di_effect_stdlib.logging.backends.registry import dependency_ids

# ============================================================================
# Public API
# ============================================================================


def logging_dependency_probe(dependency: str) -> OptionalDependencyProbe:
    """Return the dependency probe facts for one stdlib logging dependency."""
    dependency_key = dependency_descriptor(dependency).dependency_id
    return _LOGGING_DEPENDENCIES[dependency_key]


def logging_optional_dependency(dependency: str) -> OptionalDependency:
    """Return the lazy optional dependency probe for one stdlib logging dependency."""
    return logging_dependency_probe(dependency).optional_dependency


def logging_dependency_available(dependency: str, override: Optional[bool] = None) -> bool:
    """Return whether one stdlib logging optional dependency is available."""
    return optional_available(logging_optional_dependency(dependency), override)


def require_logging_dependency(
    dependency: str,
    *,
    feature: Optional[str] = None,
    label: Optional[str] = None,
    module: Optional[object] = None,
) -> DynamicValue:
    """Resolve one stdlib logging optional dependency with normalized errors."""
    descriptor = dependency_descriptor(dependency)
    return require_optional(
        logging_optional_dependency(descriptor.dependency_id),
        feature=feature or descriptor.dependency_id,
        label=label or descriptor.dependency_id,
        module=module,
    )


# ============================================================================
# Module State
# ============================================================================

_LOGGING_DEPENDENCIES = build_optional_dependency_probe_mapping_from_records(
    dependency_descriptor(dependency) for dependency in dependency_ids()
)
