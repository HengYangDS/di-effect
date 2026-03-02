"""Checkpoint store abstractions.

Responsibility: Define checkpoint store interfaces and lightweight implementations.
Usage: Use to load or persist CDC and backfill checkpoints.
Boundary: Does not manage scheduler state or retries.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from pathlib import Path
from typing import Any
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_db.sql_builder import append_where_clause
from di_effect_db.sql_builder import build_create_table_sql
from di_effect_db.sql_builder import build_insert_sql
from di_effect_db.sql_builder import build_select_sql
from di_effect_db.sql_builder import build_where_equal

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
# Types and Constants
# ============================================================================

_TABLE_NAME_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*(?:\\.[A-Za-z_][A-Za-z0-9_]*)?$')

_CHECKPOINT_COLUMNS = (
    ('key', 'TEXT'),
    ('payload', 'JSONB'),
    ('updated_at', 'TIMESTAMP DEFAULT NOW()'),
)
_CHECKPOINT_INSERT_COLUMNS = ('key', 'payload', 'updated_at')
_CHECKPOINT_INSERT_VALUES = ('%s', '%s', 'NOW()')
_CHECKPOINT_SELECT_COLUMNS = ('payload',)
_CHECKPOINT_PRIMARY_KEY = ('key',)

# ============================================================================
# Public API
# ============================================================================


class CheckpointStore:
    """Abstract checkpoint store interface.

    Notes:
        Subclasses implement load/save for persisted checkpoints.
    """

    def load(self, key: str) -> Optional[Mapping[str, object]]:
        """Load a checkpoint payload by key.

        Args:
            key: Checkpoint identifier.

        Returns:
            Stored checkpoint payload or None when missing.
        """
        raise NotImplementedError

    def save(self, key: str, checkpoint: Mapping[str, object]) -> None:
        """Persist a checkpoint payload by key.

        Args:
            key: Checkpoint identifier.
            checkpoint: Mapping payload to persist.
        """
        raise NotImplementedError


class MemoryCheckpointStore(CheckpointStore):
    """In-memory checkpoint store for tests and local runs."""

    def __init__(self) -> None:
        """Initialize an empty in-memory checkpoint store."""
        self._items: Dict[str, Mapping[str, object]] = {}

    def load(self, key: str) -> Optional[Mapping[str, object]]:
        """Load a checkpoint payload by key.

        Args:
            key: Checkpoint identifier.

        Returns:
            Stored checkpoint payload or None when missing.
        """
        return self._items.get(normalize_non_empty_str(key, field='key'))

    def save(self, key: str, checkpoint: Mapping[str, object]) -> None:
        """Save a checkpoint payload in memory.

        Args:
            key: Checkpoint identifier.
            checkpoint: Mapping payload to persist.

        Raises:
            TypeError: When checkpoint is not a mapping.
        """  # noqa: DOC502
        payload = _require_mapping(checkpoint, message='checkpoint must be a mapping')
        self._items[normalize_non_empty_str(key, field='key')] = dict(payload)


class FileCheckpointStore(CheckpointStore):
    """File-backed checkpoint store.

    Args:
        path: File path or directory for checkpoint storage.
    """

    def __init__(self, path: str) -> None:
        """Initialize a file-backed checkpoint store.

        Args:
            path: File path or directory for checkpoint storage.
        """
        self._path = Path(normalize_non_empty_str(path, field='path'))

    def _resolve_path(self, key: str) -> Path:
        """Resolve path."""
        key = normalize_non_empty_str(key, field='key')
        if self._path.suffix:
            return self._path
        safe = ''.join(ch if ch.isalnum() or ch in ('-', '_') else '_' for ch in key)
        return self._path / f'{safe}.json'

    def load(self, key: str) -> Optional[Mapping[str, object]]:
        """Load a checkpoint payload from disk.

        Args:
            key: Checkpoint identifier.

        Returns:
            Stored checkpoint payload or None when missing.

        Raises:
            TypeError: When the checkpoint payload is not a mapping.
        """  # noqa: DOC502
        path = self._resolve_path(key)
        if not path.exists():
            return None
        payload = json.loads(path.read_text(encoding='utf-8'))
        return _require_mapping(payload, message='checkpoint file must contain a mapping')

    def save(self, key: str, checkpoint: Mapping[str, object]) -> None:
        """Persist a checkpoint payload to disk.

        Args:
            key: Checkpoint identifier.
            checkpoint: Mapping payload to persist.

        Raises:
            TypeError: When checkpoint is not a mapping.
        """  # noqa: DOC502
        payload = _require_mapping(checkpoint, message='checkpoint must be a mapping')
        path = self._resolve_path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding='utf-8')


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
        """Initialize a Redis-backed checkpoint store.

        Args:
            client: Redis client instance.
            **kwargs: Unsupported extra options.

        Raises:
            ValueError: When client is missing or kwargs are provided.
        """
        if client is None:
            raise ValueError('client is required for RedisCheckpointStore')
        if kwargs:
            raise ValueError('RedisCheckpointStore does not accept extra kwargs')
        self._client = client

    def load(self, key: str) -> Optional[Mapping[str, object]]:
        """Load a checkpoint payload from Redis.

        Args:
            key: Checkpoint identifier.

        Returns:
            Stored checkpoint payload or None when missing.

        Raises:
            TypeError: When the checkpoint payload is not a mapping.
        """  # noqa: DOC502
        key = normalize_non_empty_str(key, field='key')
        raw = self._client.get(key)
        if raw is None:
            return None
        if isinstance(raw, bytes):
            raw = raw.decode('utf-8')
        payload = json.loads(raw)
        return _require_mapping(payload, message='checkpoint payload must be a mapping')

    def save(self, key: str, checkpoint: Mapping[str, object]) -> None:
        """Persist a checkpoint payload to Redis.

        Args:
            key: Checkpoint identifier.
            checkpoint: Mapping payload to persist.

        Raises:
            TypeError: When checkpoint is not a mapping.
        """  # noqa: DOC502
        payload = _require_mapping(checkpoint, message='checkpoint must be a mapping')
        key = normalize_non_empty_str(key, field='key')
        self._client.set(key, json.dumps(payload, sort_keys=True))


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
        """Initialize a Postgres-backed checkpoint store.

        Args:
            connection: DB-API connection.
            table: Table name for checkpoint storage.
            **kwargs: Unsupported extra options.

        Raises:
            ValueError: When connection is missing or kwargs are provided.
        """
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
            cursor.execute(_build_checkpoint_table_sql(self._table))
            if hasattr(self._connection, 'commit'):
                self._connection.commit()
        finally:
            closer = getattr(cursor, 'close', None)
            if callable(closer):
                closer()

    def load(self, key: str) -> Optional[Mapping[str, object]]:
        """Load a checkpoint payload from Postgres.

        Args:
            key: Checkpoint identifier.

        Returns:
            Stored checkpoint payload or None when missing.

        Raises:
            TypeError: When the stored payload is not a mapping.
        """  # noqa: DOC502
        key = normalize_non_empty_str(key, field='key')
        cursor = self._connection.cursor()
        try:
            # Table name validated by _normalize_table_name.
            sql = _build_checkpoint_select_sql(self._table)
            sql = append_where_clause(
                sql,
                [build_where_equal('key', placeholder='%s')],
            )
            cursor.execute(
                sql,  # nosec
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
        if isinstance(payload, (bytes, bytearray, memoryview)):
            payload = bytes(payload).decode('utf-8')
        payload = json.loads(payload)
        return _require_mapping(payload, message='checkpoint payload must be a mapping')

    def save(self, key: str, checkpoint: Mapping[str, object]) -> None:
        """Persist a checkpoint payload to Postgres.

        Args:
            key: Checkpoint identifier.
            checkpoint: Mapping payload to persist.

        Raises:
            TypeError: When checkpoint is not a mapping.
        """  # noqa: DOC502
        payload = _require_mapping(checkpoint, message='checkpoint must be a mapping')
        key = normalize_non_empty_str(key, field='key')
        payload_json = json.dumps(payload, sort_keys=True)
        cursor = self._connection.cursor()
        try:
            # Table name validated by _normalize_table_name.
            sql = _build_checkpoint_upsert_sql(self._table)
            cursor.execute(
                sql,  # nosec
                (key, payload_json),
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


def _build_checkpoint_table_sql(table: str) -> str:
    """Build checkpoint table DDL.

    Args:
        table (str): Checkpoint table name.

    Returns:
        str: Table DDL statement.

    Notes:
        Private helper.
    """
    return build_create_table_sql(
        table,
        _CHECKPOINT_COLUMNS,
        if_not_exists=True,
        primary_key=_CHECKPOINT_PRIMARY_KEY,
    )


def _build_checkpoint_select_sql(table: str) -> str:
    """Build checkpoint select SQL.

    Args:
        table (str): Checkpoint table name.

    Returns:
        str: Select SQL for checkpoint payloads.

    Notes:
        Private helper.
    """
    return build_select_sql(table, _CHECKPOINT_SELECT_COLUMNS)


def _build_checkpoint_upsert_sql(table: str) -> str:
    """Build checkpoint upsert SQL.

    Args:
        table (str): Checkpoint table name.

    Returns:
        str: Upsert SQL for checkpoint payloads.

    Notes:
        Private helper.
    """
    insert_sql = build_insert_sql(
        table,
        _CHECKPOINT_INSERT_COLUMNS,
        values=_CHECKPOINT_INSERT_VALUES,
    )
    return (
        '{0} ON CONFLICT (key) DO UPDATE SET payload = EXCLUDED.payload, updated_at = NOW()'
    ).format(insert_sql)


def _normalize_table_name(table: str) -> str:
    """Normalize table name.

    Args:
        table (str): Table name to normalize.

    Returns:
        str: Normalized table name.

    Raises:
        ValueError: If the table name is not a valid identifier.
    """
    normalized = normalize_non_empty_str(table, field='table')
    if not _TABLE_NAME_RE.match(normalized):
        raise ValueError('table must be a valid identifier (optionally schema-qualified)')
    return normalized


def _require_mapping(value: object, *, message: str) -> Mapping[str, object]:
    """Ensure a value is a mapping.

    Args:
        value (object): Value to validate.
        message (str): Error message for invalid values.

    Returns:
        Mapping[str, object]: Validated mapping.

    Raises:
        TypeError: If value is not a mapping.
    """
    if not isinstance(value, Mapping):
        raise TypeError(message)
    return value
