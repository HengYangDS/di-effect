"""Source query node models.

Responsibility: Define leaf relational nodes that enter the logical query plan.
Usage: Import from query planners and adapter translators that need read-node contracts.
Boundary: Leaf data models only; plan composition and relational transforms live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import di_effect_foundation.runtime.attrs as attrs

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen(slots=True)
class ReadNodeIR:
    """Logical Read operation (Scan)."""

    table_name: str
    columns: list[str] = attrs.field(factory=list)
    base_schema: str | None = None
