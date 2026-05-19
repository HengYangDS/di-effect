"""Governance asset primitives.

Responsibility: Define governed asset metadata and ownership descriptors.
Usage: Use to represent assets under governance.
Boundary: Does not persist catalog entries.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from typing import Any

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class DataAssetRef:
    """Reference to a governed data asset."""

    name: str
    version: str | None = None
    owner: str | None = None
    tags: tuple[str, ...] = field(factory=tuple)
    metadata: Mapping[str, Any] = field(factory=dict)

    def __attrs_post_init__(self) -> None:
        """Normalize asset reference fields."""
        name = normalize_non_empty_str(self.name, field='name')
        object.__setattr__(self, 'name', name)
        if self.version is not None:
            version = normalize_non_empty_str(self.version, field='version')
            object.__setattr__(self, 'version', version)
        if self.owner is not None:
            owner = normalize_non_empty_str(self.owner, field='owner')
            object.__setattr__(self, 'owner', owner)
        object.__setattr__(self, 'tags', _normalize_tags(tuple(self.tags)))
        if not isinstance(self.metadata, Mapping):
            raise TypeError('metadata must be a mapping')
        object.__setattr__(self, 'metadata', dict(self.metadata))

    @property
    def key(self) -> str:
        """Return the asset key with optional version suffix."""
        if self.version:
            return f'{self.name}:{self.version}'
        return self.name


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_tags(tags: tuple[str, ...]) -> tuple[str, ...]:
    """Normalize governance tags."""
    normalized = []
    for tag in tags:
        normalized.append(normalize_non_empty_str(tag, field='tags'))
    return tuple(normalized)
