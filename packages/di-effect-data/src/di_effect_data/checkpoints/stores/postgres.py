"""Postgres-backed checkpoint store.

Responsibility: Persist checkpoints to Postgres-compatible tables as JSON payloads.
Usage: Import when checkpoint state should live in a relational checkpoint table.
Boundary: DB-API SQL I/O only; no filesystem or Redis behavior.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from collections.abc import Mapping
from collections.abc import Mapping as MappingABC

from di_effect_adapters.database.sql.builders.clauses import append_where_clause
from di_effect_adapters.database.sql.builders.clauses import build_where_equal
from di_effect_adapters.database.sql.builders.statements import build_create_table_sql
from di_effect_adapters.database.sql.builders.statements import build_insert_sql
from di_effect_adapters.database.sql.builders.statements import build_select_sql
from di_effect_adapters.database.sql.execution.dbapi import DbApiConnection
from di_effect_adapters.database.sql.execution.dbapi import close_cursor
from di_effect_adapters.database.sql.execution.dbapi import commit_connection
from di_effect_adapters.database.sql.execution.dbapi import dbapi_connection
from di_effect_adapters.database.sql.execution.dbapi import open_dbapi_cursor
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.checkpoints.store import CheckpointStore
from di_effect_data.checkpoints.stores.validation import require_checkpoint_mapping

# ============================================================================
# Types and Constants
# ============================================================================

_TABLE_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)?$")
_CHECKPOINT_COLUMNS = (
    ("key", "TEXT"),
    ("payload", "JSONB"),
    ("updated_at", "TIMESTAMP DEFAULT NOW()"),
)
_CHECKPOINT_INSERT_COLUMNS = ("key", "payload", "updated_at")
_CHECKPOINT_INSERT_VALUES = ("%s", "%s", "NOW()")
_CHECKPOINT_SELECT_COLUMNS = ("payload",)
_CHECKPOINT_PRIMARY_KEY = ("key",)

# ============================================================================
# Public API
# ============================================================================


class PostgresCheckpointStore(CheckpointStore):
    """Postgres-backed checkpoint store (JSON payload)."""

    def __init__(
        self,
        *,
        connection: object | None = None,
        table: str = "di_effect_checkpoints",
        **kwargs: object,
    ) -> None:
        """Initialize a Postgres-backed checkpoint store."""
        if connection is None:
            raise ValueError("connection is required for PostgresCheckpointStore")
        if kwargs:
            raise ValueError("PostgresCheckpointStore does not accept extra kwargs")
        self._connection: DbApiConnection = dbapi_connection(
            connection,
            label="postgres checkpoint connection",
        )
        self._table = _normalize_table_name(table)
        self._ensure_table()

    def load(self, key: str) -> Mapping[str, object] | None:
        """Load a checkpoint payload from Postgres."""
        normalized_key = normalize_non_empty_str(key, field="key")
        cursor = open_dbapi_cursor(self._connection, label="postgres checkpoint cursor")
        try:
            sql = _build_checkpoint_select_sql(self._table)
            sql = append_where_clause(
                sql,
                [build_where_equal("key", placeholder="%s")],
            )
            cursor.execute(
                sql,  # nosec
                (normalized_key,),
            )
            row = cursor.fetchone()
        finally:
            close_cursor(cursor)
        if not row:
            return None
        payload = row[0]
        if payload is None:
            return None
        if isinstance(payload, MappingABC):
            return require_checkpoint_mapping(
                payload,
                message="checkpoint payload must be a mapping",
            )
        if isinstance(payload, (bytes, bytearray, memoryview)):
            payload_text = bytes(payload).decode("utf-8")
        elif isinstance(payload, str):
            payload_text = payload
        else:
            raise TypeError("checkpoint payload must be a mapping or JSON document")
        parsed = json.loads(payload_text)
        return require_checkpoint_mapping(parsed, message="checkpoint payload must be a mapping")

    def save(self, key: str, checkpoint: Mapping[str, object]) -> None:
        """Persist a checkpoint payload to Postgres."""
        payload = require_checkpoint_mapping(checkpoint, message="checkpoint must be a mapping")
        normalized_key = normalize_non_empty_str(key, field="key")
        payload_json = json.dumps(payload, sort_keys=True)
        cursor = open_dbapi_cursor(self._connection, label="postgres checkpoint cursor")
        try:
            sql = _build_checkpoint_upsert_sql(self._table)
            cursor.execute(
                sql,  # nosec
                (normalized_key, payload_json),
            )
            commit_connection(self._connection)
        finally:
            close_cursor(cursor)

    def _ensure_table(self) -> None:
        """Ensure the checkpoint table exists."""
        cursor = open_dbapi_cursor(self._connection, label="postgres checkpoint cursor")
        try:
            cursor.execute(_build_checkpoint_table_sql(self._table))
            commit_connection(self._connection)
        finally:
            close_cursor(cursor)


# ============================================================================
# Private Helpers
# ============================================================================


def _build_checkpoint_table_sql(table: str) -> str:
    """Build checkpoint table DDL."""
    return build_create_table_sql(
        table,
        _CHECKPOINT_COLUMNS,
        if_not_exists=True,
        primary_key=_CHECKPOINT_PRIMARY_KEY,
    )


def _build_checkpoint_select_sql(table: str) -> str:
    """Build checkpoint select SQL."""
    return build_select_sql(table, _CHECKPOINT_SELECT_COLUMNS)


def _build_checkpoint_upsert_sql(table: str) -> str:
    """Build checkpoint upsert SQL."""
    insert_sql = build_insert_sql(
        table,
        _CHECKPOINT_INSERT_COLUMNS,
        values=_CHECKPOINT_INSERT_VALUES,
    )
    return (
        f"{insert_sql} ON CONFLICT (key) DO UPDATE SET payload = EXCLUDED.payload, "
        "updated_at = NOW()"
    )


def _normalize_table_name(table: str) -> str:
    """Normalize table name."""
    normalized = normalize_non_empty_str(table, field="table")
    if not _TABLE_NAME_RE.match(normalized):
        raise ValueError("table must be a valid identifier (optionally schema-qualified)")
    return normalized
