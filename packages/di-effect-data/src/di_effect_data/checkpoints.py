"""Checkpoint store abstractions.

Responsibility: Define checkpoint store interfaces and lightweight implementations.
Usage: Use to load or persist CDC and backfill checkpoints.
Boundary: Does not manage scheduler state or retries.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CheckpointStore',
    'FileCheckpointStore',
    'MemoryCheckpointStore',
    'PostgresCheckpointStore',
    'RedisCheckpointStore',
    'resolve_checkpoint_store',
]

# ============================================================================
# Public API
# ============================================================================


class CheckpointStore:
    """Abstract checkpoint store interface.

    Notes:
        Subclasses implement load/save for persisted checkpoints.
    """

    def load(self, key: str) -> Optional[Mapping[str, object]]:
        raise NotImplementedError

    def save(self, key: str, checkpoint: Mapping[str, object]) -> None:
        raise NotImplementedError


class MemoryCheckpointStore(CheckpointStore):
    """In-memory checkpoint store for tests and local runs."""

    def __init__(self) -> None:
        self._items: Dict[str, Mapping[str, object]] = {}

    def load(self, key: str) -> Optional[Mapping[str, object]]:
        return self._items.get(normalize_non_empty_str(key, field='key'))

    def save(self, key: str, checkpoint: Mapping[str, object]) -> None:
        if not isinstance(checkpoint, Mapping):
            raise TypeError('checkpoint must be a mapping')
        self._items[normalize_non_empty_str(key, field='key')] = dict(checkpoint)


class FileCheckpointStore(CheckpointStore):
    """File-backed checkpoint store.

    Args:
        path: File path or directory for checkpoint storage.
    """

    def __init__(self, path: str) -> None:
        self._path = Path(normalize_non_empty_str(path, field='path'))

    def _resolve_path(self, key: str) -> Path:
        """Resolve path."""
        key = normalize_non_empty_str(key, field='key')
        if self._path.suffix:
            return self._path
        safe = ''.join(ch if ch.isalnum() or ch in ('-', '_') else '_' for ch in key)
        return self._path / f'{safe}.json'

    def load(self, key: str) -> Optional[Mapping[str, object]]:
        path = self._resolve_path(key)
        if not path.exists():
            return None
        payload = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(payload, Mapping):
            raise TypeError('checkpoint file must contain a mapping')
        return payload

    def save(self, key: str, checkpoint: Mapping[str, object]) -> None:
        if not isinstance(checkpoint, Mapping):
            raise TypeError('checkpoint must be a mapping')
        path = self._resolve_path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(checkpoint, indent=2, sort_keys=True), encoding='utf-8')


class RedisCheckpointStore(CheckpointStore):
    """Redis-backed checkpoint store (JSON payload).

    Compatible with Redis-protocol engines (for example, Dragonfly) when used
    with core Redis commands.

    Args:
        client: Redis client instance.
        **kwargs: Not supported; raises if provided.
    """

    def __init__(
        self,
        *,
        client: Optional[Any] = None,
        **kwargs: Any,
    ) -> None:
        if client is None:
            raise ValueError('client is required for RedisCheckpointStore')
        if kwargs:
            raise ValueError('RedisCheckpointStore does not accept extra kwargs')
        self._client = client

    def load(self, key: str) -> Optional[Mapping[str, object]]:
        key = normalize_non_empty_str(key, field='key')
        raw = self._client.get(key)
        if raw is None:
            return None
        if isinstance(raw, bytes):
            raw = raw.decode('utf-8')
        payload = json.loads(raw)
        if not isinstance(payload, Mapping):
            raise TypeError('checkpoint payload must be a mapping')
        return payload

    def save(self, key: str, checkpoint: Mapping[str, object]) -> None:
        if not isinstance(checkpoint, Mapping):
            raise TypeError('checkpoint must be a mapping')
        key = normalize_non_empty_str(key, field='key')
        payload = json.dumps(checkpoint, sort_keys=True)
        self._client.set(key, payload)


class PostgresCheckpointStore(CheckpointStore):
    """Postgres-backed checkpoint store (JSON payload).

    Args:
        connection: DB-API connection.
        table: Table name for checkpoint storage.
        **kwargs: Not supported; raises if provided.
    """

    def __init__(
        self,
        *,
        connection: Optional[Any] = None,
        table: str = 'di_effect_checkpoints',
        **kwargs: Any,
    ) -> None:
        if connection is None:
            raise ValueError('connection is required for PostgresCheckpointStore')
        if kwargs:
            raise ValueError('PostgresCheckpointStore does not accept extra kwargs')
        self._connection = connection
        self._table = _normalize_table_name(table)
        self._ensure_table()

    def _ensure_table(self) -> None:
        """Ensure table."""
        cursor = self._connection.cursor()
        try:
            cursor.execute(
                f'CREATE TABLE IF NOT EXISTS {self._table} ('
                'key TEXT PRIMARY KEY, payload JSONB, updated_at TIMESTAMP DEFAULT NOW()'
                ')'
            )
            if hasattr(self._connection, 'commit'):
                self._connection.commit()
        finally:
            closer = getattr(cursor, 'close', None)
            if callable(closer):
                closer()

    def load(self, key: str) -> Optional[Mapping[str, object]]:
        key = normalize_non_empty_str(key, field='key')
        cursor = self._connection.cursor()
        try:
            cursor.execute(
                f'SELECT payload FROM {self._table} WHERE key = %s',
                (key,),
            )
            row = cursor.fetchone()
        finally:
            closer = getattr(cursor, 'close', None)
            if callable(closer):
                closer()
        if not row:
            return None
        payload = row[0]
        if payload is None:
            return None
        if isinstance(payload, Mapping):
            return payload
        return json.loads(payload)

    def save(self, key: str, checkpoint: Mapping[str, object]) -> None:
        if not isinstance(checkpoint, Mapping):
            raise TypeError('checkpoint must be a mapping')
        key = normalize_non_empty_str(key, field='key')
        payload = json.dumps(checkpoint, sort_keys=True)
        cursor = self._connection.cursor()
        try:
            cursor.execute(
                f'INSERT INTO {self._table} (key, payload, updated_at) '
                'VALUES (%s, %s, NOW()) '
                'ON CONFLICT (key) DO UPDATE SET payload = EXCLUDED.payload, '
                'updated_at = EXCLUDED.updated_at',
                (key, payload),
            )
            if hasattr(self._connection, 'commit'):
                self._connection.commit()
        finally:
            closer = getattr(cursor, 'close', None)
            if callable(closer):
                closer()


def resolve_checkpoint_store(
    metadata: Mapping[str, object],
    *,
    default_type: str = 'file',
    factories: Optional[Mapping[str, Any]] = None,
) -> Tuple[str, CheckpointStore]:
    """Resolve a checkpoint store based on metadata.

    Args:
        metadata: Metadata payload containing checkpoint settings.
        default_type: Default store type when not specified.
        factories: Optional mapping of store factories by type.

    Returns:
        Tuple of resolved store type and store instance.

    Raises:
        ValueError: When required metadata is missing or unsupported.
    """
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


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_table_name(table: str) -> str:
    """Normalize table name."""
    return normalize_non_empty_str(table, field='table')
