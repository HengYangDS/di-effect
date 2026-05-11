"""Redis-backed checkpoint store.

Responsibility: Persist checkpoints to Redis-compatible key-value backends as JSON payloads.
Usage: Import when checkpoint state should live in a Redis-protocol service.
Boundary: Redis client I/O only; no SQL or filesystem behavior.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Mapping
from typing import Optional

from typing_extensions import Protocol

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.checkpoints.store import CheckpointStore
from di_effect_data.checkpoints.stores.validation import require_checkpoint_mapping

# ============================================================================
# Definition Support
# ============================================================================


class _RedisClient(Protocol):
    """Minimal Redis client surface required by the checkpoint store."""

    def get(self, key: str) -> object:
        """Return the raw value for one key."""
        ...

    def set(self, key: str, value: str) -> object:
        """Store one raw value."""
        ...


# ============================================================================
# Public API
# ============================================================================


class RedisCheckpointStore(CheckpointStore):
    """Redis-backed checkpoint store (JSON payload).

    Compatible with Redis-protocol engines (for example, Dragonfly) when used with core Redis
    commands.
    """

    def __init__(
        self,
        *,
        client: Optional[_RedisClient] = None,
        **kwargs: object,
    ) -> None:
        """Initialize a Redis-backed checkpoint store."""
        if client is None:
            raise ValueError('client is required for RedisCheckpointStore')
        if kwargs:
            raise ValueError('RedisCheckpointStore does not accept extra kwargs')
        self._client: _RedisClient = client

    def load(self, key: str) -> Optional[Mapping[str, object]]:
        """Load a checkpoint payload from Redis."""
        normalized_key = normalize_non_empty_str(key, field='key')
        raw = self._client.get(normalized_key)
        if raw is None:
            return None
        if not isinstance(raw, (str, bytes, bytearray)):
            raise TypeError('Redis checkpoint payload must be text or bytes')
        payload = json.loads(raw)
        return require_checkpoint_mapping(payload, message='checkpoint payload must be a mapping')

    def save(self, key: str, checkpoint: Mapping[str, object]) -> None:
        """Persist a checkpoint payload to Redis."""
        payload = require_checkpoint_mapping(checkpoint, message='checkpoint must be a mapping')
        normalized_key = normalize_non_empty_str(key, field='key')
        self._client.set(normalized_key, json.dumps(payload, sort_keys=True))
