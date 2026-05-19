"""Semantic identifier structured-key review model."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class SemanticIdentifierStructuredKeyReview:
    """One reviewed structured key suffix candidate."""

    path: str
    key: str
    decision: str
    reason: str
    candidate: str = ''
