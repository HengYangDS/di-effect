"""Data asset wrappers.

Responsibility: Wrap data objects with metadata and ownership info.
Usage: Use to pass assets through data engineering workflows.
Boundary: Does not handle storage or execution.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Optional

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DataAsset',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class DataAsset:
    """Immutable data asset wrapper with metadata.

    Attributes:
        name (str): Canonical asset name.
        data (Any): Wrapped asset payload.
        metadata (Mapping[str, Any]): Metadata attached to the asset.
        owner (Optional[str]): Optional asset owner identifier.
        description (Optional[str]): Optional human-readable description.
    """

    name: str
    data: Any
    metadata: Mapping[str, Any] = field(factory=dict)
    owner: Optional[str] = None
    description: Optional[str] = None

    def __attrs_post_init__(self) -> None:
        """Normalize fields and validate metadata after initialization.

        Raises:
            TypeError: If metadata is not a mapping.
        """
        name = normalize_non_empty_str(self.name, field='name')
        object.__setattr__(self, 'name', name)
        if self.owner is not None:
            owner = normalize_non_empty_str(self.owner, field='owner')
            object.__setattr__(self, 'owner', owner)
        if self.description is not None:
            description = normalize_non_empty_str(self.description, field='description')
            object.__setattr__(self, 'description', description)
        if not isinstance(self.metadata, Mapping):
            raise TypeError('metadata must be a mapping')
        object.__setattr__(self, 'metadata', dict(self.metadata))

    def with_metadata(self, **updates: Any) -> 'DataAsset':
        """Return a new asset with updated metadata.

        Args:
            **updates (Any): Metadata entries to merge into the asset.

        Returns:
            DataAsset: New asset with merged metadata.
        """
        merged = dict(self.metadata)
        merged.update(updates)
        return DataAsset(
            name=self.name,
            data=self.data,
            metadata=merged,
            owner=self.owner,
            description=self.description,
        )
