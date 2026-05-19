"""Provider descriptor model.

Responsibility: define the immutable provider descriptor assembled by the provider registry.
Usage: import from provider registry and focused tests when descriptor typing is needed.
Boundary: value model only; no registry state, policy compilation, or provider SDK imports.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen
from di_effect_orchestration.runtime.providers.model.facets import ProviderImage
from di_effect_orchestration.runtime.providers.model.facets import ProviderPackage
from di_effect_orchestration.runtime.providers.model.policy_bindings import ProviderPolicyBinding

# ============================================================================
# Public API
# ============================================================================


@frozen
class OrchestrationProvider:
    """Provider facets shared by compilation, projections, and local stacks."""

    provider_id: str
    package: ProviderPackage
    optional_extra: str
    export_formats: tuple[str, ...]
    capabilities: tuple[str, ...]
    policy_bindings: tuple[ProviderPolicyBinding, ...] = field(factory=tuple)
    image: ProviderImage | None = None
    default_export_format: str = 'dict'
