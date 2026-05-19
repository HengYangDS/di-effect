"""IO spec parameter helpers.

Responsibility: Merge optional parameter mappings into IO spec payloads.
Usage: Import when an IO spec builder combines explicit params with derived fields.
Boundary: No runtime IO behavior or connector-specific payload construction.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

# ============================================================================
# Public API
# ============================================================================


def merge_params(
    params: Mapping[str, object] | None,
    **extras: object | None,
) -> dict[str, object] | None:
    """Merge parameter mappings with optional extra fields."""
    merged: dict[str, object] = dict(params or {})
    for key, value in extras.items():
        if value is not None:
            merged[key] = value
    return merged or None
