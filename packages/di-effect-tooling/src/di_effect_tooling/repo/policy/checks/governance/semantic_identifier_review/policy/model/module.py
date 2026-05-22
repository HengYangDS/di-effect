"""Semantic identifier module-review model."""

# ============================================================================
# Imports
# ============================================================================

from attrs import frozen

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
