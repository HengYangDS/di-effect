"""Data asset wrappers for the canonical data package.

Responsibility: Wrap data payloads with metadata and ownership info.
Usage: Use to pass assets through data and data-engineering workflows.
Boundary: Does not handle storage or execution.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class DataAsset:
    """Immutable data asset wrapper with metadata."""

    name: str
    data: object
    metadata: Mapping[str, object] = field(factory=dict)
    owner: str | None = None
    description: str | None = None

    def __attrs_post_init__(self) -> None:
        """Normalize fields and validate metadata after initialization."""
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

    def with_metadata(self, **updates: object) -> 'DataAsset':
        """Return a new asset with updated metadata."""
        merged = dict(self.metadata)
        merged.update(updates)
        return DataAsset(
            name=self.name,
            data=self.data,
            metadata=merged,
            owner=self.owner,
            description=self.description,
        )
