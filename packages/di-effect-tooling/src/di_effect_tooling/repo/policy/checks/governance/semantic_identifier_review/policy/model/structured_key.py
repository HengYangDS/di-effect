"""Semantic identifier structured-key review model."""

# ============================================================================
# Imports
# ============================================================================

from attrs import frozen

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
