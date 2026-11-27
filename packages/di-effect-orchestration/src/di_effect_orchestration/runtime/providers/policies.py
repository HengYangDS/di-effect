"""Provider-policy compilation helpers for orchestration projections.

Responsibility: compile provider-specific policy facets from normalized metadata.
Usage: import from orchestration compilation, adapter projections, and focused tests.
Boundary: pure metadata-to-policy projection only; no provider SDK imports or orchestration graph
logic.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from typing import cast

import di_effect_orchestration.runtime.providers.registry as provider_registry
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Public API
# ============================================================================


def compile_provider_policies(metadata: Mapping[str, object]) -> Mapping[str, Mapping[str, object]]:
    """Return provider-policy facets derived from normalized metadata."""
    normalized = dict(metadata or {})
    return {
        provider: policy
        for provider in provider_registry.provider_ids()
        if (policy := _provider_policy(provider, normalized))
    }


def provider_policy(
    policies: Mapping[str, Mapping[str, object]],
    provider: str,
) -> Mapping[str, object]:
    """Return one provider policy facet from compiled policy mappings."""
    return dict(policies.get(normalize_non_empty_str(provider, field="provider"), {}))


# ============================================================================
# Private Helpers
# ============================================================================


def _provider_policy(provider: str, metadata: Mapping[str, object]) -> Mapping[str, object]:
    """Map pipeline or task metadata into one provider policy facet."""
    mapped: dict[str, object] = {}
    for binding in provider_registry.provider_policy_bindings(provider):
        if binding.metadata_key not in metadata:
            continue
        if binding.skip_when_present and binding.skip_when_present in metadata:
            continue
        if binding.container_key:
            container = cast("dict[str, object]", mapped.setdefault(binding.container_key, {}))
            container[binding.provider_key] = metadata[binding.metadata_key]
            continue
        mapped[binding.provider_key] = metadata[binding.metadata_key]
    if provider == provider_registry.PROVIDER_DAGSTER:
        partition = _partition_tag(metadata)
        if partition:
            cast("dict[str, object]", mapped.setdefault("run_tags", {}))["partition"] = partition
    return mapped


def _partition_tag(metadata: Mapping[str, object]) -> str | None:
    """Return the Dagster partition tag for metadata."""
    key = metadata.get("partition.key")
    granularity = metadata.get("partition.granularity")
    if key and granularity:
        return f"{key}:{granularity}"
    if key:
        return str(key)
    if granularity:
        return str(granularity)
    return None
