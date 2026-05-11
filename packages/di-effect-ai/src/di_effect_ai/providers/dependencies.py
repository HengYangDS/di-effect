"""AI provider optional-dependency resolution.

Responsibility: build optional dependency probes from canonical AI provider descriptors.
Usage: import from AI provider helpers and focused drift tests.
Boundary: lazy dependency probing only; no provider SDK imports or invocation behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_ai.providers.registry import provider_descriptor
from di_effect_ai.providers.registry import provider_ids
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.optional.core import OptionalDependency
from di_effect_core.optional.core import optional_available
from di_effect_core.optional.core import require_optional
from di_effect_core.optional.dependencies import OptionalDependencyProbe
from di_effect_core.optional.dependencies import (
    build_optional_dependency_probe_mapping_from_records,
)

# ============================================================================
# Public API
# ============================================================================


def ai_provider_dependency_probe(provider: str) -> OptionalDependencyProbe:
    """Return the dependency probe facts for one AI provider."""
    provider_key = provider_descriptor(provider).provider_id
    return _AI_PROVIDER_DEPENDENCIES[provider_key]


def ai_provider_optional_dependency(provider: str) -> OptionalDependency:
    """Return the lazy optional dependency probe for one AI provider."""
    return ai_provider_dependency_probe(provider).optional_dependency


def ai_provider_available(provider: str, override: Optional[bool] = None) -> bool:
    """Return whether one AI provider optional dependency is available."""
    return optional_available(ai_provider_optional_dependency(provider), override)


def require_ai_provider_dependency(
    provider: str,
    *,
    feature: Optional[str] = None,
    label: Optional[str] = None,
    module: Optional[object] = None,
) -> DynamicValue:
    """Resolve one AI provider optional dependency with normalized errors."""
    descriptor = provider_descriptor(provider)
    return require_optional(
        ai_provider_optional_dependency(descriptor.provider_id),
        feature=feature or descriptor.provider_id,
        label=label or descriptor.provider_id,
        module=module,
    )


# ============================================================================
# Module State
# ============================================================================

_AI_PROVIDER_DEPENDENCIES = build_optional_dependency_probe_mapping_from_records(
    (provider_descriptor(provider) for provider in provider_ids()),
    dependency_id_attr='provider_id',
)
