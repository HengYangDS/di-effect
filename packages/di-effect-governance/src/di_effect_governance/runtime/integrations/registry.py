"""Canonical governance integration registry.

Responsibility: hold catalog, metadata, and lineage integration facts shared by governance helpers.
Usage: import from the OpenLineage and OpenMetadata helpers, optional dependency helpers, and
tests.
Boundary: static integration metadata only; no metadata service SDK imports or emission behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from attrs import frozen

from di_effect_core.optional.catalog import ecosystem_optional_dependency_descriptor
from di_effect_core.optional.dependencies import OptionalDependencyDescriptor
from di_effect_core.optional.registry import package_registry_ids
from di_effect_core.optional.registry import registry_ids
from di_effect_core.optional.registry import registry_record
from di_effect_core.optional.registry import registry_requirement

# ============================================================================
# Types and Constants
# ============================================================================

INTEGRATION_OIDC = "oidc"
INTEGRATION_OPENLINEAGE = "openlineage"
INTEGRATION_OPENMETADATA = "openmetadata"
INTEGRATION_KIND_IDENTITY = "identity"
INTEGRATION_KIND_LINEAGE = "lineage"
INTEGRATION_KIND_METADATA = "metadata"

# ============================================================================
# Public API
# ============================================================================


@frozen
class GovernanceIntegration:
    """Integration facts for governance, metadata, catalog, and lineage systems."""

    integration_id: str
    kind: str
    capabilities: tuple[str, ...]
    package: OptionalDependencyDescriptor | None = None


def integration_ids() -> tuple[str, ...]:
    """Return canonical governance integration ids."""
    return registry_ids(_INTEGRATIONS)


def integration_descriptor(integration: str) -> GovernanceIntegration:
    """Return one governance integration descriptor."""
    return registry_record(_INTEGRATIONS, integration, field="integration")


def package_integration_ids() -> tuple[str, ...]:
    """Return integrations backed by Python optional dependencies."""
    return package_registry_ids(_INTEGRATIONS)


def integration_requirement(integration: str) -> str:
    """Return the optional dependency requirement for one package-backed integration."""
    return registry_requirement(_INTEGRATIONS, integration, field="integration")


# ============================================================================
# Module State
# ============================================================================

_INTEGRATIONS: Mapping[str, GovernanceIntegration] = {
    INTEGRATION_OIDC: GovernanceIntegration(
        integration_id=INTEGRATION_OIDC,
        kind=INTEGRATION_KIND_IDENTITY,
        package=ecosystem_optional_dependency_descriptor(
            "pyjwt",
            dependency_id=INTEGRATION_OIDC,
            optional_extra=INTEGRATION_OIDC,
        ),
        capabilities=("token.verify", "principal.map"),
    ),
    INTEGRATION_OPENLINEAGE: GovernanceIntegration(
        integration_id=INTEGRATION_OPENLINEAGE,
        kind=INTEGRATION_KIND_LINEAGE,
        package=ecosystem_optional_dependency_descriptor(
            "openlineage-python",
            dependency_id=INTEGRATION_OPENLINEAGE,
            optional_extra=INTEGRATION_OPENLINEAGE,
        ),
        capabilities=("lineage.emit", "run-event", "dataset-facets"),
    ),
    INTEGRATION_OPENMETADATA: GovernanceIntegration(
        integration_id=INTEGRATION_OPENMETADATA,
        kind=INTEGRATION_KIND_METADATA,
        package=ecosystem_optional_dependency_descriptor(
            "httpx",
            dependency_id=INTEGRATION_OPENMETADATA,
            optional_extra=INTEGRATION_OPENMETADATA,
        ),
        capabilities=("metadata.emit", "table.fqn", "table.create-request"),
    ),
}
