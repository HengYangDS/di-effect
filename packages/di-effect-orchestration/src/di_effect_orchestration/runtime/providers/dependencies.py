"""Provider optional-dependency resolution.

Responsibility: Build optional dependency probes from canonical provider descriptors.
Usage: Import from platform adapters and provider dependency tests.
Boundary: Lazy dependency probing only; no provider SDK imports or adapter projection behavior.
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
from di_effect_orchestration.runtime.providers.registry import provider_descriptor
from di_effect_orchestration.runtime.providers.registry import provider_ids

# ============================================================================
# Public API
# ============================================================================


def provider_dependency_probe(provider: str) -> OptionalDependencyProbe:
    """Return the dependency probe facts for one provider."""
    provider_key = provider_descriptor(provider).provider_id
    return _PROVIDER_DEPENDENCIES[provider_key]


def provider_optional_dependency(provider: str) -> OptionalDependency:
    """Return the lazy optional dependency probe for one provider."""
    return provider_dependency_probe(provider).optional_dependency


def provider_available(provider: str, override: Optional[bool] = None) -> bool:
    """Return whether one provider optional dependency is available."""
    return optional_available(provider_optional_dependency(provider), override)


def require_provider_dependency(
    provider: str,
    *,
    feature: Optional[str] = None,
    label: Optional[str] = None,
) -> DynamicValue:
    """Resolve one provider optional dependency with normalized error handling."""
    descriptor = provider_descriptor(provider)
    return require_optional(
        provider_optional_dependency(descriptor.provider_id),
        feature=feature or descriptor.provider_id,
        label=label or descriptor.provider_id,
    )


# ============================================================================
# Module State
# ============================================================================

_PROVIDER_DEPENDENCIES = build_optional_dependency_probe_mapping_from_records(
    (provider_descriptor(provider) for provider in provider_ids()),
    dependency_id_attr='provider_id',
    package_dependency_attr='dependency',
)
