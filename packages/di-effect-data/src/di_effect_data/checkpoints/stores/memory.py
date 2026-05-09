"""In-memory checkpoint store.

Responsibility: Persist checkpoints in process memory for tests and local runs.
Usage: Import when checkpoint state only needs process-local persistence.
Boundary: No filesystem or external service I/O.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.checkpoints.store import CheckpointStore
from di_effect_data.checkpoints.stores.validation import require_checkpoint_mapping

# ============================================================================
# Public API
# ============================================================================


class MemoryCheckpointStore(CheckpointStore):
    """In-memory checkpoint store for tests and local runs."""

    def __init__(self) -> None:
        """Initialize an empty in-memory checkpoint store."""
        self._items: Dict[str, Mapping[str, object]] = {}

    def load(self, key: str) -> Optional[Mapping[str, object]]:
        """Load a checkpoint payload by key."""
        return self._items.get(normalize_non_empty_str(key, field='key'))

    def save(self, key: str, checkpoint: Mapping[str, object]) -> None:
        """Save a checkpoint payload in memory."""
        payload = require_checkpoint_mapping(checkpoint, message='checkpoint must be a mapping')
        self._items[normalize_non_empty_str(key, field='key')] = dict(payload)
