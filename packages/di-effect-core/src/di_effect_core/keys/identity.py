"""Dependency key identity helpers.

Responsibility: Derive stable key identifiers for logs and errors so behavior stays consistent.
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
    """Return the kind label for a dependency key.

    Args:
        dep_key (DepKey): Dependency key to inspect.

    Returns:
        str: Kind label (``"type"`` or ``"name"``).

    Raises:
        TypeError: If the key is not a DepKey.
    """
    if isinstance(dep_key, TypeKey):
        return 'type'
    if isinstance(dep_key, NameKey):
        return 'name'
    raise TypeError('DepKey must be TypeKey or NameKey')


def key_canonical(dep_key: DepKey) -> str:
    """Return the canonical identifier for a dependency key.

    Args:
        dep_key (DepKey): Dependency key to inspect.

    Returns:
        str: Canonical identifier string.

    Raises:
        TypeError: If the key is not a DepKey.
    """
    if isinstance(dep_key, TypeKey):
        return dep_key.canonical
    if isinstance(dep_key, NameKey):
        return dep_key.canonical
    raise TypeError('DepKey must be TypeKey or NameKey')


def key_display(dep_key: object) -> str:
    """Return a human-friendly display label for a dependency key.

    Args:
        dep_key (object): Dependency key to inspect.

    Returns:
        str: Display label string.

    Raises:
        TypeError: If the key is not a DepKey.
    """
    if isinstance(dep_key, TypeKey):
        return dep_key.display
    if isinstance(dep_key, NameKey):
        return dep_key.display or dep_key.canonical
    display = getattr(dep_key, 'display', None)
    if isinstance(display, str) and display:
        return display
    canonical = getattr(dep_key, 'canonical', None)
    if isinstance(canonical, str) and canonical:
        return canonical
    raise TypeError('DepKey must be TypeKey or NameKey')


def key_id(dep_key: DepKey) -> str:
    """Return the combined kind+canonical identifier for a key.

    Args:
        dep_key (DepKey): Dependency key to format.

    Returns:
        str: Identifier string in ``"kind:canonical"`` form.
    """
    return f'{key_kind(dep_key)}:{key_canonical(dep_key)}'
