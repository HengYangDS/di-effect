"""Catalog primitives.

Responsibility: Define catalog entries and metadata shapes.
Usage: Use to model data catalog records.
Boundary: Does not implement catalog storage.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_governance.assets import DataAssetRef

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Catalog',
    'CatalogEntry',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class CatalogEntry:
    """Catalog entry for a governed asset.

    Attributes:
        asset (DataAssetRef): Governed asset reference.
        description (Optional[str]): Optional catalog description.
        schema (Optional[Mapping[str, Any]]): Optional schema metadata.
        metadata (Mapping[str, Any]): Additional catalog metadata.
    """

    asset: DataAssetRef
    description: Optional[str] = None
    schema: Optional[Mapping[str, Any]] = None
    metadata: Mapping[str, Any] = field(factory=dict)

    def __attrs_post_init__(self) -> None:
        """Validate schema and normalize metadata.

        Raises:
            TypeError: If ``schema`` or ``metadata`` is not a mapping.
        """
        if self.schema is not None and not isinstance(self.schema, Mapping):
            raise TypeError('schema must be a mapping')
        if not isinstance(self.metadata, Mapping):
            raise TypeError('metadata must be a mapping')
        object.__setattr__(self, 'metadata', dict(self.metadata))


class Catalog:
    """In-memory catalog for data assets."""

    def __init__(self) -> None:
        """Initialize an empty catalog."""
        self._entries: Dict[str, CatalogEntry] = {}

    def register(self, entry: CatalogEntry) -> None:
        """Register a catalog entry.

        Args:
            entry (CatalogEntry): Catalog entry to store.
        """
        self._entries[entry.asset.key] = entry

    def get(self, asset_key: str) -> Optional[CatalogEntry]:
        """Retrieve a catalog entry by asset key.

        Args:
            asset_key (str): Asset key identifier.

        Returns:
            Optional[CatalogEntry]: Catalog entry if present, otherwise `None`.
        """
        return self._entries.get(asset_key)

    def list_entries(self) -> Tuple[CatalogEntry, ...]:
        """List all catalog entries.

        Returns:
            Tuple[CatalogEntry, ...]: Registered catalog entries.
        """
        return tuple(self._entries.values())
