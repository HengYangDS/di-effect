"""Governance catalog core.

Responsibility: Define catalog entries and metadata shapes.
Usage: Use to model in-memory governed catalog records.
Boundary: Does not implement external catalog persistence.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_compat.runtime.attrs import mutable
from di_effect_governance.catalog.assets import DataAssetRef

# ============================================================================
# Public API
# ============================================================================


@frozen
class CatalogEntry:
    """Catalog entry for a governed asset."""

    asset: DataAssetRef
    description: Optional[str] = None
    schema: Optional[Mapping[str, Any]] = None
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

    _entries: Dict[str, CatalogEntry] = field(factory=dict, init=False)

    def register(self, entry: CatalogEntry) -> None:
        """Register a catalog entry."""
        self._entries[entry.asset.key] = entry

    def get(self, asset_key: str) -> Optional[CatalogEntry]:
        """Retrieve a catalog entry by asset key."""
        return self._entries.get(asset_key)

    def list_entries(self) -> Tuple[CatalogEntry, ...]:
        """List all catalog entries."""
        return tuple(self._entries.values())
