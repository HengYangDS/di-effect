"""Semantic identifier module-review model."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class SemanticIdentifierModuleReview:
    """One reviewed Python module naming bucket."""

    path: str
    decision: str
    reason: str
    candidate: str = ''
