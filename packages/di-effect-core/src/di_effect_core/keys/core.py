"""Dependency key types for registry addressing.

Responsibility: Define key types for lookup so typing stays consistent.
Usage: Use to construct explicit dependency keys.
Boundary: No registry mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional
from typing import Tuple
from typing import Type
from typing import Union

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_core.normalize.path import normalize_dotted_name

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Path',
    'TypeKey',
    'NameKey',
    'DepKey',
]

# ============================================================================
# Types and Constants
# ============================================================================

Path = Tuple[str, ...]
DepKey = Union['TypeKey', 'NameKey']

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class TypeKey:
    """Explicit type-based dependency key.

    Attributes:
        dep_type (Type[Any]): Dependency type used as the lookup key.
    """

    dep_type: Type[Any] = attrs.field()

    @property
    def canonical(self) -> str:
        """Return the canonical identifier for the type key."""
        return f'{self.dep_type.__module__}.{self.dep_type.__qualname__}'

    @property
    def module(self) -> str:
        """Return the module name for the dependency type."""
        return self.dep_type.__module__

    @property
    def qualname(self) -> str:
        """Return the qualified name for the dependency type."""
        return self.dep_type.__qualname__

    @property
    def display(self) -> str:
        """Return a display label for the dependency type."""
        return self.dep_type.__qualname__

    def __str__(self) -> str:
        """Return the canonical string representation.

        Returns:
            str: Canonical key string.
        """
        return self.canonical


@attrs.frozen
class NameKey:
    """Explicit name-based dependency key.

    Attributes:
        canonical (str): Canonical normalized dependency name.
        display (Optional[str]): Optional display label for the dependency name.
    """

    canonical: str = attrs.field()
    display: Optional[str] = attrs.field(default=None)

    def __attrs_post_init__(self) -> None:
        """Normalize canonical and display names."""
        canonical = _normalize_name(self.canonical)
        object.__setattr__(self, 'canonical', canonical)
        if self.display is None:
            object.__setattr__(self, 'display', canonical)

    @property
    def name(self) -> str:
        """Return the canonical name for the key."""
        return self.canonical

    def __str__(self) -> str:
        """Return the canonical string representation.

        Returns:
            str: Canonical key string.
        """
        return self.canonical


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_name(value: str) -> str:
    """Normalize a dependency name.

    Args:
        value (str): Raw dependency name.

    Returns:
        str: Normalized dependency name.
    """
    return normalize_dotted_name(value, field='NameKey canonical')
