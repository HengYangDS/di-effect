"""IO spec parameter helpers.

Responsibility: Merge optional parameter mappings into IO spec payloads.
Usage: Import when an IO spec builder combines explicit params with derived fields.
Boundary: No runtime IO behavior or connector-specific payload construction.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional

# ============================================================================
# Public API
# ============================================================================


def merge_params(
    params: Optional[Mapping[str, object]],
    **extras: Optional[object],
) -> Optional[Dict[str, object]]:
    """Merge parameter mappings with optional extra fields."""
    merged: Dict[str, object] = dict(params or {})
    for key, value in extras.items():
        if value is not None:
            merged[key] = value
    return merged or None
