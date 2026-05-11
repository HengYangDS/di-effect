"""Canonical data-quality integration registry.

Responsibility: hold transform and data-quality SDK facts shared by quality helpers.
Usage: import from quality engine adapters, optional dependency helpers, and drift tests.
Boundary: static integration metadata only; no dbt, Great Expectations, or Soda imports.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.optional.catalog import ecosystem_optional_dependency_descriptor
from di_effect_core.optional.dependencies import OptionalDependencyDescriptor
from di_effect_core.optional.registry import registry_ids
from di_effect_core.optional.registry import registry_record
from di_effect_core.optional.registry import registry_requirement

# ============================================================================
# Types and Constants
# ============================================================================

INTEGRATION_DBT = 'dbt'
INTEGRATION_GREAT_EXPECTATIONS = 'great_expectations'
INTEGRATION_SODA = 'soda'

# ============================================================================
# Public API
# ============================================================================


@frozen
class DataQualityIntegration:
    """Integration facts for data-quality and transform SDKs."""

    integration_id: str
    package: OptionalDependencyDescriptor
    capabilities: Tuple[str, ...]


def integration_ids() -> Tuple[str, ...]:
    """Return canonical data-quality integration ids."""
    return registry_ids(_INTEGRATIONS)


def integration_descriptor(integration: str) -> DataQualityIntegration:
    """Return one data-quality integration descriptor."""
    return registry_record(_INTEGRATIONS, integration, field='integration')


def integration_requirement(integration: str) -> str:
    """Return the optional dependency requirement for one integration."""
    return registry_requirement(_INTEGRATIONS, integration, field='integration')


# ============================================================================
# Module State
# ============================================================================

_INTEGRATIONS: Mapping[str, DataQualityIntegration] = {
    INTEGRATION_DBT: DataQualityIntegration(
        integration_id=INTEGRATION_DBT,
        package=ecosystem_optional_dependency_descriptor(
            'dbt-core',
            dependency_id=INTEGRATION_DBT,
            optional_extra=INTEGRATION_DBT,
        ),
        capabilities=('transform.compile', 'manifest.parse', 'lineage.source-map'),
    ),
    INTEGRATION_GREAT_EXPECTATIONS: DataQualityIntegration(
        integration_id=INTEGRATION_GREAT_EXPECTATIONS,
        package=ecosystem_optional_dependency_descriptor(
            'great-expectations',
            dependency_id=INTEGRATION_GREAT_EXPECTATIONS,
            optional_extra=INTEGRATION_GREAT_EXPECTATIONS,
        ),
        capabilities=('quality.expectation', 'quality.validation', 'quality.report'),
    ),
    INTEGRATION_SODA: DataQualityIntegration(
        integration_id=INTEGRATION_SODA,
        package=ecosystem_optional_dependency_descriptor(
            'soda-core-pandas-dask',
            dependency_id=INTEGRATION_SODA,
            optional_extra=INTEGRATION_SODA,
        ),
        capabilities=('quality.sodacl', 'quality.scan', 'quality.report'),
    ),
}
