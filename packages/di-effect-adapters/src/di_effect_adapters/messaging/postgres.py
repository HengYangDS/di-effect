"""Postgres-backed event store adapters.

Responsibility: Persist and list normalized event envelopes in Postgres-compatible stores.
Usage: Import to append/list events through DB-API connections or psycopg factories.
Boundary: No Kafka delivery behavior.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from collections.abc import Mapping as MappingABC
from datetime import datetime

from di_effect_adapters.database.sql.builders.clauses import append_where_clause
from di_effect_adapters.database.sql.builders.clauses import build_where_equal
from di_effect_adapters.database.sql.builders.statements import build_insert_sql
from di_effect_adapters.database.sql.builders.statements import build_select_sql
from di_effect_adapters.database.sql.execution.dbapi import DbApiConnection
from di_effect_adapters.database.sql.execution.dbapi import DbApiCursor
from di_effect_adapters.database.sql.execution.dbapi import close_connection
from di_effect_adapters.database.sql.execution.dbapi import close_cursor
from di_effect_adapters.database.sql.execution.dbapi import commit_connection
from di_effect_adapters.database.sql.execution.dbapi import dbapi_connection
from di_effect_adapters.database.sql.execution.dbapi import open_dbapi_cursor
from di_effect_adapters.database.sql.execution.dbapi import rollback_connection
from di_effect_adapters.integrations.dependencies import adapter_optional_dependency
from di_effect_adapters.integrations.dependencies import require_adapter_dependency
from di_effect_adapters.integrations.registry import DEPENDENCY_POSTGRES
from di_effect_adapters.messaging.events import Event
from di_effect_adapters.messaging.payload import mapping_to_dict
from di_effect_core.normalize.projection.mapping import mapping_payload
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable

# ============================================================================
# Types and Constants
# ============================================================================

_PSYCOPG = adapter_optional_dependency(DEPENDENCY_POSTGRES)
_TABLE_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_EVENT_COLUMNS = (
    "event_id",
    "event_type",
    "payload",
    "metadata",
    "occurred_at",
)

# ============================================================================
# Public API
# ============================================================================


class PostgresEventStore:
    """Postgres-backed event store adapter."""

    def __init__(
        self, connection: object, *, table: str = "events", close_on_exit: bool = False
    ) -> None:
        """Initialize a Postgres-backed event store."""
        self._connection: DbApiConnection = dbapi_connection(
            connection,
            label="postgres connection",
        )
        self._table = _validate_table_name(table)
        self._close_on_exit = close_on_exit

    def append(self, event: Event) -> None:
        """Append an event to the store."""
        _append_stored_event(self._connection, table=self._table, event=event)

    def list_events(self, *, event_type: str | None = None) -> tuple[Event, ...]:
        """List stored events."""
        return _list_stored_events(
            self._connection,
            table=self._table,
            event_type=event_type,
        )

    def close(self) -> None:
        """Close the underlying connection if configured."""
        if self._close_on_exit:
            close_connection(self._connection)


def postgres_event_store(
    *,
    connection: object | None = None,
    psycopg_module: object | None = None,
    table: str = "events",
    **connect_kwargs: object,
) -> PostgresEventStore:
    """Create a PostgresEventStore from a connection or psycopg2 connect."""
    conn = _resolve_connection(
        connection=connection,
        psycopg_module=psycopg_module,
        kwargs=connect_kwargs,
    )
    close_on_exit = connection is None
    return PostgresEventStore(conn, table=table, close_on_exit=close_on_exit)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_connection(
    *,
    connection: object | None,
    psycopg_module: object | None,
    kwargs: dict[str, object],
) -> DbApiConnection:
    """Resolve a Postgres connection instance."""
    if connection is not None:
        return dbapi_connection(connection, label="postgres connection")
    module = require_adapter_dependency(
        DEPENDENCY_POSTGRES,
        feature="psycopg2",
        label="psycopg2",
        module=psycopg_module,
    )
    factory = getattr(module, "connect", None)
    factory = require_callable(factory, message="psycopg2 connect not found")
    return dbapi_connection(factory(**dict(kwargs)), label="postgres connection")


def _build_event_insert_sql(table: str) -> str:
    """Build insert SQL for event payloads."""
    return build_insert_sql(
        table,
        _EVENT_COLUMNS,
        placeholder_style="format",
    )


def _build_event_select_sql(table: str) -> str:
    """Build select SQL for event payloads."""
    return build_select_sql(table, _EVENT_COLUMNS)


def _validate_table_name(table: str) -> str:
    """Validate event table names."""
    if not _TABLE_PATTERN.match(table):
        raise ValueError("table must be a simple identifier")
    return table


def _append_stored_event(
    connection: DbApiConnection,
    *,
    table: str,
    event: Event,
) -> None:
    """Append a normalized event to a Postgres-backed store."""
    cursor = open_dbapi_cursor(connection, label="postgres cursor")
    try:
        cursor.execute(
            _build_event_insert_sql(table),  # nosec
            _event_insert_params(event),
        )
        commit_connection(connection)
    except BaseException:
        rollback_connection(connection)
        raise
    finally:
        close_cursor(cursor)


def _list_stored_events(
    connection: DbApiConnection,
    *,
    table: str,
    event_type: str | None = None,
) -> tuple[Event, ...]:
    """List stored events from a Postgres-backed store."""
    cursor = open_dbapi_cursor(connection, label="postgres cursor")
    try:
        _execute_event_select(cursor, table=table, event_type=event_type)
        rows = cursor.fetchall()
    except BaseException:
        rollback_connection(connection)
        raise
    finally:
        close_cursor(cursor)
    return tuple(_event_from_row(row) for row in rows)


def _event_insert_params(event: Event) -> tuple[object, ...]:
    """Return DB-API parameters for one stored event row."""
    return (
        event.event_id,
        event.event_type,
        json.dumps(mapping_to_dict(event.payload)),
        json.dumps(mapping_to_dict(event.metadata)),
        event.occurred_at,
    )


def _execute_event_select(
    cursor: DbApiCursor,
    *,
    table: str,
    event_type: str | None,
) -> None:
    """Execute the event-store select for all rows or one filtered event type."""
    select_sql = _build_event_select_sql(table)
    if event_type is None:
        cursor.execute(select_sql)  # nosec
        return
    normalized = normalize_non_empty_str(event_type, field="event_type")
    filtered_sql = append_where_clause(
        select_sql,
        [build_where_equal("event_type", placeholder="%s")],
    )
    cursor.execute(filtered_sql, (normalized,))  # nosec


def _event_from_row(row: tuple[object, ...]) -> Event:
    """Decode one event-store row into a normalized event."""
    event_id, event_type_value, payload, metadata, occurred_at = row
    return Event(
        event_id=str(event_id),
        event_type=str(event_type_value),
        payload=_coerce_mapping(payload),
        metadata=_coerce_mapping(metadata),
        occurred_at=_coerce_datetime(occurred_at),
    )


def _coerce_mapping(value: object) -> dict[str, object]:
    """Coerce DB row payload values into mapping-like objects."""
    if isinstance(value, MappingABC):
        return mapping_payload(value)
    if isinstance(value, (str, bytes, bytearray)):
        parsed = json.loads(value)
        if isinstance(parsed, MappingABC):
            return mapping_payload(parsed)
    raise TypeError("event row payload must be a mapping")


def _coerce_datetime(value: object) -> datetime:
    """Return a datetime from one event row timestamp."""
    if isinstance(value, datetime):
        return value
    raise TypeError("event row occurred_at must be a datetime")
