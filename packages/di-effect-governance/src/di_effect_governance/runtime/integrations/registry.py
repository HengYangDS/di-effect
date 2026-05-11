"""Canonical governance integration registry.

Responsibility: hold catalog, metadata, and lineage integration facts shared by governance helpers.
Usage: import from DataHub/OpenLineage/OpenMetadata adapters, optional dependency helpers, and tests.
Boundary: static integration metadata only; no metadata service SDK imports or emission behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.optional.catalog import ecosystem_optional_dependency_descriptor
from di_effect_core.optional.dependencies import OptionalDependencyDescriptor
from di_effect_core.optional.registry import package_registry_ids
from di_effect_core.optional.registry import registry_ids
from di_effect_core.optional.registry import registry_record
from di_effect_core.optional.registry import registry_requirement

# ============================================================================
# Types and Constants
# ============================================================================

INTEGRATION_DATAHUB = 'datahub'
INTEGRATION_OPENLINEAGE = 'openlineage'
INTEGRATION_OPENMETADATA = 'openmetadata'
INTEGRATION_MARQUEZ = 'marquez'
INTEGRATION_KIND_CATALOG = 'catalog'
INTEGRATION_KIND_LINEAGE = 'lineage'
INTEGRATION_KIND_METADATA = 'metadata'
INTEGRATION_KIND_SERVICE = 'service'

# ============================================================================
# Public API
# ============================================================================


@frozen
class GovernanceIntegration:
    """Integration facts for governance, metadata, catalog, and lineage systems."""

    integration_id: str
    kind: str
    capabilities: Tuple[str, ...]
    package: Optional[OptionalDependencyDescriptor] = None
    service: Optional[str] = None


def integration_ids() -> Tuple[str, ...]:
    """Return canonical governance integration ids."""
    return registry_ids(_INTEGRATIONS)


def integration_descriptor(integration: str) -> GovernanceIntegration:
    """Return one governance integration descriptor."""
    return registry_record(_INTEGRATIONS, integration, field='integration')


def package_integration_ids() -> Tuple[str, ...]:
    """Return integrations backed by Python optional dependencies."""
    return package_registry_ids(_INTEGRATIONS)


def integration_requirement(integration: str) -> str:
    """Return the optional dependency requirement for one package-backed integration."""
    return registry_requirement(_INTEGRATIONS, integration, field='integration')


# ============================================================================
# Module State
# ============================================================================

_INTEGRATIONS: Mapping[str, GovernanceIntegration] = {
    INTEGRATION_DATAHUB: GovernanceIntegration(
        integration_id=INTEGRATION_DATAHUB,
        kind=INTEGRATION_KIND_CATALOG,
        package=ecosystem_optional_dependency_descriptor(
            'acryl-datahub',
            dependency_id=INTEGRATION_DATAHUB,
            optional_extra=INTEGRATION_DATAHUB,
        ),
        capabilities=('catalog.emit', 'dataset.urn', 'metadata.change-event'),
    ),
    INTEGRATION_OPENLINEAGE: GovernanceIntegration(
        integration_id=INTEGRATION_OPENLINEAGE,
        kind=INTEGRATION_KIND_LINEAGE,
        package=ecosystem_optional_dependency_descriptor(
            'openlineage-python',
            dependency_id=INTEGRATION_OPENLINEAGE,
            optional_extra=INTEGRATION_OPENLINEAGE,
        ),
        capabilities=('lineage.emit', 'run-event', 'dataset-facets'),
    ),
    INTEGRATION_OPENMETADATA: GovernanceIntegration(
        integration_id=INTEGRATION_OPENMETADATA,
        kind=INTEGRATION_KIND_METADATA,
        package=ecosystem_optional_dependency_descriptor(
            'openmetadata-ingestion',
            dependency_id=INTEGRATION_OPENMETADATA,
            optional_extra=INTEGRATION_OPENMETADATA,
        ),
        capabilities=('metadata.emit', 'table.fqn', 'catalog.sync'),
    ),
    INTEGRATION_MARQUEZ: GovernanceIntegration(
        integration_id=INTEGRATION_MARQUEZ,
        kind=INTEGRATION_KIND_SERVICE,
        service='marquez',
        capabilities=('openlineage.backend', 'lineage.query', 'lineage.ui'),
    ),
}
