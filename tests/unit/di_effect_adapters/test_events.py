"""Tests for di_effect_adapters.messaging.events."""

# ============================================================================
# Imports
# ============================================================================

import datetime
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

import pytest

import di_effect_adapters.messaging.kafka as kafka_module
from di_effect_adapters.database.sql.builders.clauses import append_where_clause
from di_effect_adapters.database.sql.builders.clauses import build_where_equal
from di_effect_adapters.database.sql.builders.statements import build_insert_sql
from di_effect_adapters.database.sql.builders.statements import build_select_sql
from di_effect_adapters.messaging.kafka import KafkaEventPublisher
from di_effect_adapters.messaging.kafka import kafka_publish_event
from di_effect_adapters.messaging.postgres import PostgresEventStore
from di_effect_adapters.messaging.postgres import postgres_event_store
from di_effect_contracts.events import new_event
from di_effect_core.exceptions.resolution.optional import DependencyError

# ============================================================================
# Test Data
# ============================================================================

_EVENT_COLUMNS = (
    'event_id',
    'event_type',
    'payload',
    'metadata',
    'occurred_at',
)

# ============================================================================
# Fakes
# ============================================================================


class FakeProducer:
    def __init__(self) -> None:
        self.sent: List[
            Tuple[str, Optional[object], Optional[bytes], Optional[Sequence[Tuple[str, bytes]]]]
        ] = []

    def send(
        self,
        topic: str,
        value: Optional[object] = None,
        key: Optional[bytes] = None,
        headers: Optional[Sequence[Tuple[str, bytes]]] = None,
    ) -> Tuple[str, Optional[object], Optional[bytes], Optional[Sequence[Tuple[str, bytes]]]]:
        record = (topic, value, key, headers)
        self.sent.append(record)
        return record


class FakeKafkaProducer(FakeProducer):
    last_instance = None

    def __init__(self, **kwargs: object) -> None:
        super().__init__()
        self.kwargs = kwargs
        FakeKafkaProducer.last_instance = self


class FakeKafkaModule:
    KafkaProducer = FakeKafkaProducer


class FakeCursor:
    def __init__(self, rows: Sequence[Tuple[object, ...]]) -> None:
        self.rows = list(rows)
        self.executed = []
        self.closed = False

    def execute(self, query: str, params: Optional[Tuple[object, ...]] = None) -> None:
        self.executed.append((query, params))

    def fetchall(self) -> List[Tuple[object, ...]]:
        return list(self.rows)

    def close(self) -> None:
        self.closed = True


class FakeConnection:
    def __init__(self, rows: Optional[Sequence[Tuple[object, ...]]] = None) -> None:
        self.rows = list(rows or [])
        self.cursors = []
        self.commits = 0
        self.closed = False

    def cursor(self) -> FakeCursor:
        cursor = FakeCursor(self.rows)
        self.cursors.append(cursor)
        return cursor

    def commit(self) -> None:
        self.commits += 1

    def close(self) -> None:
        self.closed = True


class FakePsycopgModule:
    last_kwargs = None
    last_connection = None

    @staticmethod
    def connect(**kwargs: object) -> FakeConnection:
        FakePsycopgModule.last_kwargs = kwargs
        FakePsycopgModule.last_connection = FakeConnection()
        return FakePsycopgModule.last_connection


# ============================================================================
# Tests
# ============================================================================


def test_kafka_publish_event_with_producer() -> None:
    event = new_event('type', {'x': 1})
    producer = FakeProducer()
    result = kafka_publish_event(
        event,
        topic=' orders ',
        producer=producer,
        serializer=lambda _evt: 'payload',
        headers=(('source', b'test'),),
        key=b'k',
    )
    assert result[0] == 'orders'
    assert result[1] == b'payload'
    assert result[2] == b'k'
    assert result[3] == (('source', b'test'),)


def test_kafka_publish_event_with_module() -> None:
    event = new_event('type', {'x': 2})
    result = kafka_publish_event(
        event,
        topic='topic',
        kafka_module=FakeKafkaModule,
        bootstrap_servers='localhost:9092',
    )
    assert FakeKafkaProducer.last_instance.kwargs == {'bootstrap_servers': 'localhost:9092'}
    assert result[0] == 'topic'


def test_kafka_publish_event_missing_producer_class() -> None:
    event = new_event('type', {'x': 2})

    class NoProducerModule:
        pass

    with pytest.raises(AttributeError):
        kafka_publish_event(event, topic='topic', kafka_module=NoProducerModule)


def test_kafka_dependency_error_passthrough(monkeypatch: pytest.MonkeyPatch) -> None:
    event = new_event('type', {'x': 3})
    err = DependencyError('missing')

    def _raise(*_args: object, **_kwargs: object) -> object:
        raise err

    monkeypatch.setattr(
        kafka_module,
        'require_adapter_dependency',
        _raise,
    )
    with pytest.raises(DependencyError):
        kafka_publish_event(event, topic='topic')


def test_kafka_dependency_error_wrapped(monkeypatch: pytest.MonkeyPatch) -> None:
    event = new_event('type', {'x': 4})
    err = DependencyError('Failed to import kafka: boom')

    def _raise(*_args: object, **_kwargs: object) -> object:
        raise err

    monkeypatch.setattr(
        kafka_module,
        'require_adapter_dependency',
        _raise,
    )
    with pytest.raises(DependencyError) as excinfo:
        kafka_publish_event(event, topic='topic')
    assert 'Failed to import kafka' in excinfo.value.message


def test_kafka_publish_event_requires_send() -> None:
    event = new_event('type', {'x': 3})

    class NoSend:
        pass

    with pytest.raises(AttributeError):
        kafka_publish_event(event, topic='topic', producer=NoSend())


def test_kafka_event_publisher_wrapper() -> None:
    event = new_event('type', {'x': 4})
    producer = FakeProducer()
    publisher = KafkaEventPublisher(producer, topic='topic')
    publisher.publish(event)
    assert producer.sent[0][0] == 'topic'


def test_postgres_event_store_append_and_list() -> None:
    event = new_event('orders', {'x': 1})
    rows = [
        (
            event.event_id,
            event.event_type,
            '{"x": 1}',
            '{"source": "unit"}',
            event.occurred_at,
        )
    ]
    connection = FakeConnection(rows=rows)
    store = PostgresEventStore(connection, table='events')
    store.append(event)

    assert connection.commits == 1
    insert_query, params = connection.cursors[0].executed[0]
    assert insert_query == build_insert_sql('events', _EVENT_COLUMNS, placeholder_style='format')
    assert params[0] == event.event_id

    events = store.list_events()
    assert len(events) == 1
    assert events[0].event_id == event.event_id
    assert events[0].payload == {'x': 1}
    assert events[0].metadata.to_dict() == {'source': 'unit'}


def test_postgres_event_store_list_filters() -> None:
    now = datetime.datetime(2025, 1, 1)
    rows = [('1', 'orders', {'x': 1}, {'source': 'unit'}, now)]
    connection = FakeConnection(rows=rows)
    store = PostgresEventStore(connection, table='events')
    store.list_events(event_type=' orders ')

    select_query, params = connection.cursors[-1].executed[0]
    expected_query = append_where_clause(
        build_select_sql('events', _EVENT_COLUMNS),
        [build_where_equal('event_type', placeholder='%s')],
    )
    assert select_query == expected_query
    assert params == ('orders',)


def test_postgres_event_store_wrapper_creates_connection() -> None:
    store = postgres_event_store(psycopg_module=FakePsycopgModule, table='events', host='db')
    assert isinstance(store, PostgresEventStore)
    assert FakePsycopgModule.last_kwargs == {'host': 'db'}
