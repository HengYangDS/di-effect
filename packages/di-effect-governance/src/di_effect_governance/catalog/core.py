"""Governance catalog core.

Responsibility: Define catalog entries and metadata shapes.
Usage: Use to model in-memory governed catalog records.
Boundary: Does not implement external catalog persistence.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from typing import Any

from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen
from di_effect_foundation.runtime.attrs import mutable
from di_effect_governance.catalog.assets import DataAssetRef

# ============================================================================
# Public API
# ============================================================================


@frozen
class CatalogEntry:
    """Catalog entry for a governed asset."""

    asset: DataAssetRef
    description: str | None = None
    schema: Mapping[str, Any] | None = None
    metadata: Mapping[str, Any] = field(factory=dict)

    def __attrs_post_init__(self) -> None:
        """Validate schema and normalize metadata."""
        if self.schema is not None and not isinstance(self.schema, Mapping):
            raise TypeError('schema must be a mapping')
        if not isinstance(self.metadata, Mapping):
            raise TypeError('metadata must be a mapping')
        object.__setattr__(self, 'metadata', dict(self.metadata))


@mutable
class Catalog:
    """In-memory catalog for data assets."""

    _entries: dict[str, CatalogEntry] = field(factory=dict, init=False)

    def register(self, entry: CatalogEntry) -> None:
        """Register a catalog entry."""
        self._entries[entry.asset.key] = entry

    def get(self, asset_key: str) -> CatalogEntry | None:
        """Retrieve a catalog entry by asset key."""
        return self._entries.get(asset_key)

    def list_entries(self) -> tuple[CatalogEntry, ...]:
        """List all catalog entries."""
        return tuple(self._entries.values())
