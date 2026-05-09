"""JSON-safe normalization helpers for evidence payloads.

Responsibility: coerce evidence metadata into JSON-serializable structures.
Usage: imported by evidence lifecycle modules before writing manifests or indexes.
Boundary: pure value normalization only.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping

# ============================================================================
# Public API
# ============================================================================


def safe_json(value: object) -> object:
    """Coerce a value into JSON-serializable form."""
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Mapping):
        return {str(key): safe_json(val) for key, val in value.items()}
    if isinstance(value, Iterable) and not isinstance(value, (bytes, bytearray)):
        return [safe_json(item) for item in value]
    return str(value)
