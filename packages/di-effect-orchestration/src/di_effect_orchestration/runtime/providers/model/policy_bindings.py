"""Provider policy binding facets.

Responsibility: define immutable metadata-to-provider policy binding descriptors.
Usage: import from provider registry and policy projection modules.
Boundary: value models only; no provider registry state or policy compilation.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class ProviderPolicyBinding:
    """Metadata-to-provider policy binding."""

    metadata_key: str
    provider_key: str
    container_key: str | None = None
    skip_when_present: str | None = None
