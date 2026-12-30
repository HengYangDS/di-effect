"""Dependency key types for registry addressing.

Responsibility: Define key types for lookup so typing stays consistent.
Usage: Use to construct explicit dependency keys.
Boundary: No registry mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

from typing import Any

import attrs

from di_effect_core.normalize.path import normalize_dotted_name

# ============================================================================
# Types and Constants
# ============================================================================

Path = tuple[str, ...]
type DepKey = TypeKey | NameKey
type DepKeyInput = DepKey | type[object]

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class TypeKey:
    """Explicit type-based dependency key."""

    dep_type: type[Any] = attrs.field()

    @property
    def canonical(self) -> str:
        """Return the canonical identifier for the type key."""
        return f"{self.dep_type.__module__}.{self.dep_type.__qualname__}"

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
        """Return the canonical string representation."""
        return self.canonical


@attrs.frozen
class NameKey:
    """Explicit name-based dependency key."""

    canonical: str = attrs.field()
    display: str | None = attrs.field(default=None, eq=False)

    def __attrs_post_init__(self) -> None:
        """Normalize canonical and display names."""
        canonical = _normalize_name(self.canonical)
        object.__setattr__(self, "canonical", canonical)
        if self.display is None:
            object.__setattr__(self, "display", canonical)

    @property
    def name(self) -> str:
        """Return the canonical name for the key."""
        return self.canonical

    def __str__(self) -> str:
        """Return the canonical string representation."""
        return self.canonical


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_name(value: str) -> str:
    """Normalize a dependency name."""
    return normalize_dotted_name(value, field="NameKey canonical")
