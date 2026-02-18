"""Dependency key metadata helpers.

Responsibility: Provide structured metadata for dependency keys.
Usage: Use when emitting diagnostics or events.
Boundary: No registry mutation or normalization.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_core.keys.core import DepKey
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'key_metadata',
]

# ============================================================================
# Public API
# ============================================================================


def key_metadata(dep_key: DepKey) -> Dict[str, object]:
    if isinstance(dep_key, TypeKey):
        return {
            'kind': 'type',
            'canonical': dep_key.canonical,
            'display': dep_key.display,
            'module': dep_key.module,
            'qualname': dep_key.qualname,
        }
    if isinstance(dep_key, NameKey):
        return {
            'kind': 'name',
            'canonical': dep_key.canonical,
            'display': dep_key.display or dep_key.canonical,
        }
    raise TypeError('DepKey must be TypeKey or NameKey')
