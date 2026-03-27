"""External event store adapters.

Responsibility: Bridge di-effect events to external stores to keep core transport-agnostic.
Usage: Use to publish events or persist them via Kafka/Postgres adapters.
Boundary: No orchestration, retries, or ordering guarantees beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import re
from collections.abc import Mapping as MappingABC
from typing import Any
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Union

from di_effect_compat.map_backend import MapBackend
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import require_callable
from di_effect_core.optional.core import require_optional
from di_effect_db.sql_builder import append_where_clause
from di_effect_db.sql_builder import build_insert_sql
from di_effect_db.sql_builder import build_select_sql
from di_effect_db.sql_builder import build_where_equal
from di_effect_events.events import Event

# ============================================================================
# Dependency Guard
# ============================================================================

_KAFKA = optional('kafka-python', import_path='kafka')
_PSYCOPG = optional('psycopg2-binary', import_path='psycopg2')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'KafkaEventPublisher',
    'PostgresEventStore',
    'kafka_publish_event',
    'postgres_event_store',
]

# ============================================================================
# Types and Constants
# ============================================================================

_TABLE_PATTERN = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')

_EVENT_COLUMNS = (
    'event_id',
    'event_type',
    'payload',
    'metadata',
    'occurred_at',
)

# ============================================================================
# Public API
# ============================================================================


def kafka_publish_event(
    event: Event,
    *,
    topic: str,
    producer: Optional[Any] = None,
    kafka_module: Optional[Any] = None,
    serializer: Optional[Any] = None,
    key: Optional[bytes] = None,
    headers: Optional[Sequence[Tuple[str, bytes]]] = None,
    **producer_kwargs: Any,
) -> Any:
    """Publish an event to Kafka using kafka-python.

    Args:
        event (Event): Event to publish.
        topic (str): Kafka topic name.
        producer (Optional[Any]): Optional Kafka producer instance.
        kafka_module (Optional[Any]): Optional `kafka-python` module override.
        serializer (Optional[Any]): Optional callable used to serialize the event.
        key (Optional[bytes]): Optional message key.
        headers (Optional[Sequence[Tuple[str, bytes]]]): Optional Kafka headers.
        **producer_kwargs (Any): Extra producer kwargs for producer construction.

    Returns:
        Any: Kafka producer `send` result.
    """
    normalized_topic = normalize_non_empty_str(topic, field='topic')
    active_producer = _resolve_kafka_producer(
        producer=producer,
        kafka_module=kafka_module,
        kwargs=producer_kwargs,
    )
    payload = serializer(event) if serializer is not None else _serialize_event(event)
    if isinstance(payload, str):
        payload = payload.encode('utf-8')
    send = getattr(active_producer, 'send', None)
    send = require_callable(send, message='Kafka producer send method not found')
    return send(normalized_topic, value=payload, key=key, headers=headers)


class KafkaEventPublisher:
    """Kafka event publisher wrapper."""

    def __init__(self, producer: Any, *, topic: str) -> None:
        """Initialize a Kafka event publisher.

        Args:
            producer (Any): Kafka producer instance.
            topic (str): Topic name to publish to.
        """
        self._producer = producer
        self._topic = normalize_non_empty_str(topic, field='topic')

    def publish(self, event: Event) -> Any:
        """Publish an event to Kafka.

        Args:
            event (Event): Event to publish.

        Returns:
            Any: Kafka producer `send` result.
        """
        return kafka_publish_event(event, topic=self._topic, producer=self._producer)


class PostgresEventStore:
    """Postgres-backed event store adapter."""

    def __init__(
        self, connection: Any, *, table: str = 'events', close_on_exit: bool = False
    ) -> None:
        """Initialize a Postgres-backed event store.

        Args:
            connection (Any): DB-API connection.
            table (str): Table name for stored events.
            close_on_exit (bool): Whether to close the connection on exit.
        """
        self._connection = connection
        self._table = _validate_table_name(table)
        self._close_on_exit = close_on_exit

    def append(self, event: Event) -> None:
        """Append an event to the store.

        Args:
            event (Event): Event to persist.
        """
        cursor = self._connection.cursor()
        try:
            # Table name validated by _validate_table_name.
            sql = _build_event_insert_sql(self._table)
            cursor.execute(
                sql,  # nosec
                (
                    event.event_id,
                    event.event_type,
                    json.dumps(_mapping_to_dict(event.payload)),
                    json.dumps(_mapping_to_dict(event.metadata)),
                    event.occurred_at,
                ),
            )
            if hasattr(self._connection, 'commit'):
                self._connection.commit()
        finally:
            if hasattr(cursor, 'close'):
                cursor.close()

    def list_events(self, *, event_type: Optional[str] = None) -> Tuple[Event, ...]:
        """List stored events.

        Args:
            event_type (Optional[str]): Optional event type filter.

        Returns:
            Tuple[Event, ...]: Stored events.
        """
        cursor = self._connection.cursor()
        try:
            select_sql = _build_event_select_sql(self._table)
            if event_type is None:
                # Table name validated by _validate_table_name.
                cursor.execute(select_sql)  # nosec
            else:
                normalized = normalize_non_empty_str(event_type, field='event_type')
                # Table name validated by _validate_table_name.
                filtered_sql = append_where_clause(
                    select_sql,
                    [build_where_equal('event_type', placeholder='%s')],
                )
                cursor.execute(filtered_sql, (normalized,))  # nosec
            rows = cursor.fetchall()
        finally:
            if hasattr(cursor, 'close'):
                cursor.close()
        events = []
        for row in rows:
            event_id, event_type_value, payload, metadata, occurred_at = row
            payload_dict = payload if isinstance(payload, Mapping) else json.loads(payload)
            metadata_dict = metadata if isinstance(metadata, Mapping) else json.loads(metadata)
            events.append(
                Event(
                    event_id=str(event_id),
                    event_type=str(event_type_value),
                    payload=payload_dict,
                    metadata=metadata_dict,
                    occurred_at=occurred_at,
                )
            )
        return tuple(events)

    def close(self) -> None:
        """Close the underlying connection if configured."""
        if self._close_on_exit and hasattr(self._connection, 'close'):
            self._connection.close()


def postgres_event_store(
    *,
    connection: Optional[Any] = None,
    psycopg_module: Optional[Any] = None,
    table: str = 'events',
    **connect_kwargs: Any,
) -> PostgresEventStore:
    """Create a PostgresEventStore from a connection or psycopg2 connect.

    Args:
        connection (Optional[Any]): Existing connection; create one if `None`.
        psycopg_module (Optional[Any]): Optional psycopg2 module override.
        table (str): Table name for stored events.
        **connect_kwargs (Any): psycopg2 connect kwargs.

    Returns:
        PostgresEventStore: Configured `PostgresEventStore`.
    """
    conn = _resolve_connection(
        connection=connection, psycopg_module=psycopg_module, kwargs=connect_kwargs
    )
    close_on_exit = connection is None
    return PostgresEventStore(conn, table=table, close_on_exit=close_on_exit)


# ============================================================================
# Private Helpers
# ============================================================================


def _build_event_insert_sql(table: str) -> str:
    """Build insert SQL for event payloads.

    Args:
        table (str): Event table name.

    Returns:
        str: Insert SQL for event payloads.
    """
    return build_insert_sql(
        table,
        _EVENT_COLUMNS,
        placeholder_style='format',
    )


def _build_event_select_sql(table: str) -> str:
    """Build select SQL for event payloads.

    Args:
        table (str): Event table name.

    Returns:
        str: Select SQL for event payloads.
    """
    return build_select_sql(table, _EVENT_COLUMNS)


def _event_to_dict(event: Event) -> Mapping[str, Any]:
    """Return an event payload as a plain mapping.

    Args:
        event (Event): Event to convert.

    Returns:
        Mapping[str, Any]: Plain event payload mapping.
    """
    return {
        'event_id': event.event_id,
        'event_type': event.event_type,
        'payload': _mapping_to_dict(event.payload),
        'metadata': _mapping_to_dict(event.metadata),
        'occurred_at': event.occurred_at.isoformat(),
    }


def _mapping_to_dict(value: Union[Mapping[str, Any], MapBackend[str, Any]]) -> dict:
    """Return a plain dict from Mapping or MapBackend.

    Args:
        value (Union[Mapping[str, Any], MapBackend[str, Any]]): Mapping-like value to normalize.

    Returns:
        dict: Plain dictionary copy of the mapping.
    """
    if isinstance(value, MappingABC):
        return dict(value)
    return value.to_dict()


def _serialize_event(event: Event) -> bytes:
    """Serialize an event for transport.

    Args:
        event (Event): Event to serialize.

    Returns:
        bytes: UTF-8 encoded event payload.
    """
    data = json.dumps(_event_to_dict(event), sort_keys=True)
    return data.encode('utf-8')


def _resolve_kafka_producer(
    *,
    producer: Optional[Any],
    kafka_module: Optional[Any],
    kwargs: Mapping[str, Any],
) -> Any:
    """Resolve kafka producer.

    Args:
        producer (Optional[Any]): Optional pre-built Kafka producer.
        kafka_module (Optional[Any]): Optional `kafka-python` module override.
        kwargs (Mapping[str, Any]): Producer construction kwargs.

    Returns:
        Any: Active Kafka producer instance.
    """
    if producer is not None:
        return producer
    module = require_optional(_KAFKA, feature='kafka', label='kafka', module=kafka_module)
    factory = getattr(module, 'KafkaProducer', None)
    factory = require_callable(factory, message='KafkaProducer not found')
    return factory(**dict(kwargs))


def _validate_table_name(table: str) -> str:
    """Validate table name.

    Args:
        table (str): Table name to validate.

    Returns:
        str: Validated table name.

    Raises:
        ValueError: If the table name is not a simple SQL identifier.
    """
    if not _TABLE_PATTERN.match(table):
        raise ValueError('table must be a simple identifier')
    return table


def _resolve_connection(
    *,
    connection: Optional[Any],
    psycopg_module: Optional[Any],
    kwargs: Mapping[str, Any],
) -> Any:
    """Resolve connection.

    Args:
        connection (Optional[Any]): Optional pre-built database connection.
        psycopg_module (Optional[Any]): Optional psycopg2 module override.
        kwargs (Mapping[str, Any]): Connection construction kwargs.

    Returns:
        Any: Active database connection.
    """
    if connection is not None:
        return connection
    module = require_optional(_PSYCOPG, feature='psycopg2', label='psycopg2', module=psycopg_module)
    factory = getattr(module, 'connect', None)
    factory = require_callable(factory, message='psycopg2 connect not found')
    return factory(**dict(kwargs))
