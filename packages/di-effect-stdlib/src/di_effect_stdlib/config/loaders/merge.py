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

from di_effect_core.exceptions.config import ConfigError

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
        *mappings (Mapping[str, Any]): Mapping layers to merge in order.

    Returns:
        Dict[str, Any]: Merged dictionary (later layers override earlier ones).

    Raises:
        ConfigError: If any layer is not a mapping.
    """
    merged: Dict[str, Any] = {}
    for mapping in mappings:
        if not mapping:
            continue
        if not isinstance(mapping, Mapping):
            raise ConfigError('Config layers must be mappings')
        merged = _deep_merge_dicts(merged, mapping)
    return merged


# ============================================================================
# Private Helpers
# ============================================================================


def _deep_merge_dicts(base: Mapping[str, Any], overlay: Mapping[str, Any]) -> Dict[str, Any]:
    """Deep-merge two mapping layers.

    Args:
        base (Mapping[str, Any]): Base mapping to copy before merging.
        overlay (Mapping[str, Any]): Overlay mapping whose values take precedence.

    Returns:
        Dict[str, Any]: Deep-merged dictionary.
    """
    updated = dict(base)
    for key, value in overlay.items():
        if key in updated and isinstance(updated[key], Mapping) and isinstance(value, Mapping):
            updated[key] = _deep_merge_dicts(updated[key], value)
        else:
            updated[key] = value
    return updated
