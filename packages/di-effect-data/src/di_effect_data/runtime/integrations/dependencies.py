"""Data-runtime integration optional-dependency resolution.

Responsibility: build optional dependency probes from canonical data-runtime descriptors.
Usage: import from schedule, streaming, tabular, lakehouse, and compute helpers.
Boundary: lazy dependency probing only; no dataframe, filesystem, or compute imports.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.optional.core import OptionalDependency
from di_effect_core.optional.dependencies import OptionalDependencyProbe
from di_effect_core.optional.dependencies import (
    build_optional_dependency_probe_mapping_from_records,
)
from di_effect_data.runtime.integrations.registry import dependency_descriptor
from di_effect_data.runtime.integrations.registry import dependency_ids

# ============================================================================
# Public API
# ============================================================================


def data_runtime_dependency_probe(dependency: str) -> OptionalDependencyProbe:
    """Return the dependency probe facts for one data-runtime dependency."""
    dependency_key = dependency_descriptor(dependency).dependency_id
    return _DATA_RUNTIME_DEPENDENCIES[dependency_key]


def data_runtime_optional_dependency(dependency: str) -> OptionalDependency:
    """Return the lazy optional dependency probe for one data-runtime dependency."""
    return data_runtime_dependency_probe(dependency).optional_dependency


# ============================================================================
# Module State
# ============================================================================

_DATA_RUNTIME_DEPENDENCIES = build_optional_dependency_probe_mapping_from_records(
    dependency_descriptor(dependency) for dependency in dependency_ids()
)
