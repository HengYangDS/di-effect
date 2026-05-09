"""Checkpoint store resolution helpers.

Responsibility: Resolve checkpoint store implementations from metadata contracts.
Usage: Import when selecting checkpoint persistence based on metadata or factory overrides.
Boundary: Resolution only; no direct backend-specific persistence logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_data.checkpoints.store import CheckpointStore
from di_effect_data.checkpoints.stores.file import FileCheckpointStore

# ============================================================================
# Public API
# ============================================================================


def resolve_checkpoint_store(
    metadata: Mapping[str, object],
    *,
    default_type: str = 'file',
    factories: Optional[Mapping[str, Any]] = None,
) -> Tuple[str, CheckpointStore]:
    """Resolve a checkpoint store based on metadata."""
    store_type = str(metadata.get('checkpoint.store.type') or default_type)
    store_uri = metadata.get('checkpoint.store.uri')
    if store_type in ('file', 'object'):
        if not store_uri:
            raise ValueError('checkpoint.store.uri is required for file/object stores')
        return store_type, FileCheckpointStore(str(store_uri))
    if store_type and not store_uri:
        raise ValueError('checkpoint.store.uri is required when checkpoint.store.type is set')
    if factories:
        factory = factories.get(store_type)
        if factory:
            return store_type, factory(metadata)
    raise ValueError(f'unsupported checkpoint store: {store_type}')
