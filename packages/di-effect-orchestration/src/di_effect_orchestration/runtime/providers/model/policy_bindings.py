"""Provider policy binding facets.

Responsibility: define immutable metadata-to-provider policy binding descriptors.
Usage: import from provider registry and policy projection modules.
Boundary: value models only; no provider registry state or policy compilation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class ProviderPolicyBinding:
    """Metadata-to-provider policy binding."""

    metadata_key: str
    provider_key: str
    container_key: Optional[str] = None
    skip_when_present: Optional[str] = None
