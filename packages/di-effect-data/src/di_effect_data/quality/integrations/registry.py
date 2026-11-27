"""Canonical data-quality integration registry.

Responsibility: hold transform and data-quality SDK facts shared by quality helpers.
Usage: import from quality engine adapters, optional dependency helpers, and drift tests.
Boundary: static integration metadata only; no dbt or Great Expectations imports.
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

# ============================================================================
# Types and Constants
# ============================================================================

INTEGRATION_DBT = "dbt"
INTEGRATION_GREAT_EXPECTATIONS = "great_expectations"

# Integration ids that were removed, each with the reason a caller is told.
_REMOVED_INTEGRATIONS: Mapping[str, str] = {
    "soda": (
        "the 'soda' data-quality integration was removed: soda-core-pandas-dask 3.5.6, "
        "its last release, requires distributed 2023.7.1, which carries CVE-2026-23528 and "
        "cannot be installed with the Dask this package supports; use the built-in checks or "
        "the 'great_expectations' integration"
    ),
}

# ============================================================================
# Public API
# ============================================================================


@frozen
class DataQualityIntegration:
    """Integration facts for data-quality and transform SDKs."""

    integration_id: str
    package: OptionalDependencyDescriptor
    capabilities: tuple[str, ...]


def integration_ids() -> tuple[str, ...]:
    """Return canonical data-quality integration ids."""
    return registry_ids(_INTEGRATIONS)


def integration_descriptor(integration: str) -> DataQualityIntegration:
    """Return one data-quality integration descriptor; a removed id is refused with its reason."""
    try:
        return registry_record(_INTEGRATIONS, integration, field="integration")
    except KeyError as exc:
        removal = _REMOVED_INTEGRATIONS.get(str(exc.args[0]))
        if removal is None:
            raise
        raise KeyError(removal) from exc


def integration_requirement(integration: str) -> str:
    """Return the optional dependency requirement for one integration."""
    return integration_descriptor(integration).package.requirement


# ============================================================================
# Module State
# ============================================================================

_INTEGRATIONS: Mapping[str, DataQualityIntegration] = {
    INTEGRATION_DBT: DataQualityIntegration(
        integration_id=INTEGRATION_DBT,
        package=ecosystem_optional_dependency_descriptor(
            "dbt-core",
            dependency_id=INTEGRATION_DBT,
            optional_extra=INTEGRATION_DBT,
        ),
        capabilities=("transform.compile", "manifest.parse", "lineage.source-map"),
    ),
    INTEGRATION_GREAT_EXPECTATIONS: DataQualityIntegration(
        integration_id=INTEGRATION_GREAT_EXPECTATIONS,
        package=ecosystem_optional_dependency_descriptor(
            "great-expectations",
            dependency_id=INTEGRATION_GREAT_EXPECTATIONS,
            optional_extra=INTEGRATION_GREAT_EXPECTATIONS,
        ),
        capabilities=("quality.expectation", "quality.validation", "quality.report"),
    ),
}
