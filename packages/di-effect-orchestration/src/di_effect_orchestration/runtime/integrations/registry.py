"""Canonical orchestration integration registry.

Responsibility: hold non-provider orchestration integration facts used by the reactive helpers.
Usage: import from reactive helpers, optional dependency helpers, and drift tests.
Boundary: static integration metadata only; no reactive or provider SDK imports.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from attrs import frozen

from di_effect_core.optional.catalog import ecosystem_optional_dependency_descriptor
from di_effect_core.optional.dependencies import OptionalDependencyDescriptor
from di_effect_core.optional.registry import registry_ids
from di_effect_core.optional.registry import registry_record
from di_effect_core.optional.registry import registry_requirement

# ============================================================================
# Types and Constants
# ============================================================================

INTEGRATION_RX = "rx"

# ============================================================================
# Public API
# ============================================================================


@frozen
class OrchestrationIntegration:
    """Integration facts for orchestration-adjacent optional SDKs."""

    integration_id: str
    package: OptionalDependencyDescriptor
    capabilities: tuple[str, ...]


def integration_ids() -> tuple[str, ...]:
    """Return canonical orchestration integration ids."""
    return registry_ids(_INTEGRATIONS)


def integration_descriptor(integration: str) -> OrchestrationIntegration:
    """Return one integration descriptor."""
    return registry_record(_INTEGRATIONS, integration, field="integration")


def integration_requirement(integration: str) -> str:
    """Return the optional dependency requirement for one integration."""
    return registry_requirement(_INTEGRATIONS, integration, field="integration")


# ============================================================================
# Module State
# ============================================================================

_INTEGRATIONS: Mapping[str, OrchestrationIntegration] = {
    INTEGRATION_RX: OrchestrationIntegration(
        integration_id=INTEGRATION_RX,
        package=ecosystem_optional_dependency_descriptor(
            "rx",
            dependency_id=INTEGRATION_RX,
            optional_extra=INTEGRATION_RX,
        ),
        capabilities=("reactive.observable", "backpressure"),
    ),
}
