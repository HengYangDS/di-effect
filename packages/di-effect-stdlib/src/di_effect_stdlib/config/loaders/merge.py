"""Mapping merge helpers for configuration layers.

Responsibility: Merge configuration mappings recursively so behavior stays consistent.
Usage: Use when combining layered config sources.
Boundary: No file loading or parsing.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Mapping

from di_effect_core.exceptions.config import ConfigError as _ConfigError

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'merge_mappings',
]

# ============================================================================
# Public API
# ============================================================================


def merge_mappings(*mappings: Mapping[str, Any]) -> Dict[str, Any]:
    """Merge mappings with recursive dict merging.

    Args:
        *mappings: Mapping layers to merge in order.
    Returns:
        Merged dictionary (later layers override earlier ones).
    Raises:
        _ConfigError: If any layer is not a mapping.
    """
    merged: Dict[str, Any] = {}
    for mapping in mappings:
        if not mapping:
            continue
        if not isinstance(mapping, Mapping):
            raise _ConfigError('Config layers must be mappings')
        merged = _deep_merge_dicts(merged, mapping)
    return merged


# ============================================================================
# Private Helpers
# ============================================================================


def _deep_merge_dicts(base: Dict[str, Any], overlay: Mapping[str, Any]) -> Dict[str, Any]:
    """Internal helper for deep merge dicts."""
    updated = dict(base)
    for key, value in overlay.items():
        if key in updated and isinstance(updated[key], dict) and isinstance(value, Mapping):
            updated[key] = _deep_merge_dicts(updated[key], value)
        else:
            updated[key] = value
    return updated
