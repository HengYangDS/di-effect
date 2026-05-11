"""Governance integration optional-dependency resolution.

Responsibility: build optional dependency probes from canonical governance integration descriptors.
Usage: import from catalog/lineage adapters and focused dependency tests.
Boundary: lazy dependency probing only; no metadata service SDK imports or emission behavior.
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
from di_effect_governance.runtime.integrations.registry import integration_descriptor
from di_effect_governance.runtime.integrations.registry import integration_ids

# ============================================================================
# Public API
# ============================================================================


def governance_dependency_probe(integration: str) -> OptionalDependencyProbe:
    """Return the dependency probe facts for one governance integration."""
    integration_key = integration_descriptor(integration).integration_id
    return _GOVERNANCE_DEPENDENCIES[integration_key]


def governance_optional_dependency(integration: str) -> OptionalDependency:
    """Return the lazy optional dependency probe for one governance integration."""
    return governance_dependency_probe(integration).optional_dependency


def governance_integration_available(
    integration: str,
    override: Optional[bool] = None,
) -> bool:
    """Return whether one governance integration optional dependency is available."""
    return optional_available(governance_optional_dependency(integration), override)


def require_governance_dependency(
    integration: str,
    *,
    feature: Optional[str] = None,
    label: Optional[str] = None,
    module: Optional[object] = None,
) -> DynamicValue:
    """Resolve one governance integration optional dependency with normalized errors."""
    descriptor = integration_descriptor(integration)
    return require_optional(
        governance_optional_dependency(descriptor.integration_id),
        feature=feature or descriptor.integration_id,
        label=label or descriptor.integration_id,
        module=module,
    )


# ============================================================================
# Module State
# ============================================================================

_GOVERNANCE_DEPENDENCIES = build_optional_dependency_probe_mapping_from_records(
    (integration_descriptor(integration) for integration in integration_ids()),
    dependency_id_attr='integration_id',
)
