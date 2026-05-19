"""CDC event timestamp helpers.

Responsibility: Validate and extract required CDC source timestamps.
Usage: Import when CDC event/state modules depend on `source_ts` semantics.
Boundary: No event normalization, sorting, or checkpoint persistence.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

# ============================================================================
# Public API
# ============================================================================


def require_source_ts(event: Mapping[str, object]) -> str:
    """Require a CDC source timestamp."""
    value = event.get('source_ts')
    if value:
        return str(value)
    raise ValueError('cdc event missing source_ts')
