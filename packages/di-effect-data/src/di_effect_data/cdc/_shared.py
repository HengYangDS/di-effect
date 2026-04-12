"""CDC shared helpers.

Responsibility: Provide internal helpers shared by CDC submodules.
Usage: Internal only; import within di_effect_data.cdc.
Boundary: Not part of the public API.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _require_source_ts(event: Mapping[str, object]) -> str:
    """Require source timestamp.

    Args:
        event (Mapping[str, object]): CDC event mapping.

    Returns:
        str: Source timestamp string.

    Raises:
        ValueError: When source_ts is missing.
    """
    value = event.get('source_ts')
    if value:
        return str(value)
    raise ValueError('cdc event missing source_ts')
