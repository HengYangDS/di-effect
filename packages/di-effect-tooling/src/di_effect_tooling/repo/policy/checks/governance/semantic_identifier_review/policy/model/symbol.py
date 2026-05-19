"""Semantic identifier symbol-review model."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class SemanticIdentifierSymbolReview:
    """One reviewed public Python symbol naming bucket."""

    path: str
    symbol: str
    decision: str
    reason: str
