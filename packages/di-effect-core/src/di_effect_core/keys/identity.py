"""Dependency key identity helpers.

Responsibility: Derive stable key identifiers for logs and errors.
Usage: Use to format keys for diagnostics and reporting.
Boundary: No registry mutation or resolution logic.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.keys.core import DepKey
from di_effect_core.keys.core import NameKey
from di_effect_core.keys.core import TypeKey

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'key_kind',
    'key_canonical',
    'key_display',
    'key_id',
]

# ============================================================================
# Public API
# ============================================================================


def key_kind(dep_key: DepKey) -> str:
    if isinstance(dep_key, TypeKey):
        return 'type'
    if isinstance(dep_key, NameKey):
        return 'name'
    raise TypeError('DepKey must be TypeKey or NameKey')


def key_canonical(dep_key: DepKey) -> str:
    if isinstance(dep_key, TypeKey):
        return dep_key.canonical
    if isinstance(dep_key, NameKey):
        return dep_key.canonical
    raise TypeError('DepKey must be TypeKey or NameKey')


def key_display(dep_key: DepKey) -> str:
    if isinstance(dep_key, TypeKey):
        return dep_key.display
    if isinstance(dep_key, NameKey):
        return dep_key.display or dep_key.canonical
    raise TypeError('DepKey must be TypeKey or NameKey')


def key_id(dep_key: DepKey) -> str:
    return f'{key_kind(dep_key)}:{key_canonical(dep_key)}'
