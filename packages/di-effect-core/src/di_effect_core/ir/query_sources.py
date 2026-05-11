"""Source query node models.

Responsibility: Define leaf relational nodes that enter the logical query plan.
Usage: Import from query planners and adapter translators that need read-node contracts.
Boundary: Leaf data models only; plan composition and relational transforms live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional

import di_effect_compat.runtime.attrs as attrs

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen(slots=True)
class ReadNodeIR:
    """Logical Read operation (Scan)."""

    table_name: str
    columns: List[str] = attrs.field(factory=list)
    base_schema: Optional[str] = None
