"""Orchestration integration optional-dependency resolution.

Responsibility: build optional dependency probes from canonical integration descriptors.
Usage: import from stream/reactive helpers and focused dependency tests.
Boundary: lazy dependency probing only; no broker, reactive, or provider SDK imports.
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
from di_effect_orchestration.runtime.integrations.registry import integration_descriptor
from di_effect_orchestration.runtime.integrations.registry import integration_ids

# ============================================================================
# Public API
# ============================================================================


def integration_dependency_probe(integration: str) -> OptionalDependencyProbe:
    """Return the dependency probe facts for one integration."""
    integration_key = integration_descriptor(integration).integration_id
    return _INTEGRATION_DEPENDENCIES[integration_key]


def integration_optional_dependency(integration: str) -> OptionalDependency:
    """Return the lazy optional dependency probe for one integration."""
    return integration_dependency_probe(integration).optional_dependency


def integration_available(integration: str, override: Optional[bool] = None) -> bool:
    """Return whether one integration optional dependency is available."""
    return optional_available(integration_optional_dependency(integration), override)


def require_integration_dependency(
    integration: str,
    *,
    feature: Optional[str] = None,
    label: Optional[str] = None,
    module: Optional[object] = None,
) -> DynamicValue:
    """Resolve one integration optional dependency with normalized error handling."""
    descriptor = integration_descriptor(integration)
    return require_optional(
        integration_optional_dependency(descriptor.integration_id),
        feature=feature or descriptor.integration_id,
        label=label or descriptor.integration_id,
        module=module,
    )


# ============================================================================
# Module State
# ============================================================================

_INTEGRATION_DEPENDENCIES = build_optional_dependency_probe_mapping_from_records(
    (integration_descriptor(integration) for integration in integration_ids()),
    dependency_id_attr='integration_id',
)
