"""Dynamic facet policy metadata model."""

# ============================================================================
# Imports
# ============================================================================

from attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class DynamicFacetPolicyMetadata:
    """Tracked identity metadata for the dynamic facet policy."""

    version: int
    status: str
    updated: str
