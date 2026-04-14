"""Tests for di_effect_orchestration.events.adapters."""

# ============================================================================
# Imports
# ============================================================================

import datetime

import pytest

import di_effect_orchestration.events.adapters as adapters_module
from di_effect_core.exceptions.optional import DependencyError
from di_effect_adapters.db.sql_builder import append_where_clause
from di_effect_adapters.db.sql_builder import build_where_equal
from di_effect_orchestration.events.adapters import KafkaEventPublisher
from di_effect_orchestration.events.adapters import PostgresEventStore
from di_effect_orchestration.events.adapters import kafka_publish_event
from di_effect_orchestration.events.adapters import postgres_event_store
from di_effect_orchestration.events import new_event

# ============================================================================
# Helpers
# ============================================================================


class FakeProducer:
    def __init__(self):
        self.sent = []

    def send(self, topic, value=None, key=None, headers=None):
        record = (topic, value, key, headers)
        self.sent.append(record)
        return record


class FakeKafkaProducer(FakeProducer):
    last_instance = None

    def __init__(self, **kwargs):
        super(FakeKafkaProducer, self).__init__()
        self.kwargs = kwargs
        FakeKafkaProducer.last_instance = self


class FakeKafkaModule:
    KafkaProducer = FakeKafkaProducer


class FakeOptional:
    def __init__(self, exc):
        self._exc = exc

    def require(self, _feature=''):
        raise self._exc


class FakeCursor:
    def __init__(self, rows):
        self.rows = list(rows)
        self.executed = []
        self.closed = False

    def execute(self, query, params=None):
        self.executed.append((query, params))

    def fetchall(self):
        return list(self.rows)

    def close(self):
        self.closed = True


class FakeConnection:
    def __init__(self, rows=None):
        self.rows = list(rows or [])
        self.cursors = []
        self.commits = 0
        self.closed = False

    def cursor(self):
        cursor = FakeCursor(self.rows)
        self.cursors.append(cursor)
        return cursor

    def commit(self):
        self.commits += 1

    def close(self):
        self.closed = True


class FakePsycopgModule:
    last_kwargs = None
    last_connection = None

    @staticmethod
    def connect(**kwargs):
        FakePsycopgModule.last_kwargs = kwargs
        FakePsycopgModule.last_connection = FakeConnection()
        return FakePsycopgModule.last_connection


# ============================================================================
# Tests
# ============================================================================


def test_kafka_publish_event_with_producer():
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


def test_kafka_publish_event_with_module():
    event = new_event('type', {'x': 2})
    result = kafka_publish_event(
        event,
        topic='topic',
        kafka_module=FakeKafkaModule,
        bootstrap_servers='localhost:9092',
    )
    assert FakeKafkaProducer.last_instance.kwargs == {'bootstrap_servers': 'localhost:9092'}
    assert result[0] == 'topic'


def test_kafka_publish_event_missing_producer_class():
    event = new_event('type', {'x': 2})

    class NoProducerModule:
        pass

    with pytest.raises(AttributeError):
        kafka_publish_event(event, topic='topic', kafka_module=NoProducerModule)


def test_kafka_dependency_error_passthrough(monkeypatch):
    event = new_event('type', {'x': 3})
    err = DependencyError('missing')
    monkeypatch.setattr(adapters_module, '_KAFKA', FakeOptional(err))
    with pytest.raises(DependencyError):
        kafka_publish_event(event, topic='topic')


def test_kafka_dependency_error_wrapped(monkeypatch):
    event = new_event('type', {'x': 4})
    monkeypatch.setattr(adapters_module, '_KAFKA', FakeOptional(RuntimeError('boom')))
    with pytest.raises(DependencyError) as excinfo:
        kafka_publish_event(event, topic='topic')
    assert 'Failed to import kafka' in excinfo.value.message


def test_kafka_publish_event_requires_send():
    event = new_event('type', {'x': 3})

    class NoSend:
        pass

    with pytest.raises(AttributeError):
        kafka_publish_event(event, topic='topic', producer=NoSend())


def test_kafka_event_publisher_wrapper():
    event = new_event('type', {'x': 4})
    producer = FakeProducer()
    publisher = KafkaEventPublisher(producer, topic='topic')
    publisher.publish(event)
    assert producer.sent[0][0] == 'topic'


def test_postgres_event_store_append_and_list():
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
    assert insert_query == adapters_module._build_event_insert_sql('events')
    assert params[0] == event.event_id

    events = store.list_events()
    assert len(events) == 1
    assert events[0].event_id == event.event_id
    assert events[0].payload == {'x': 1}
    assert events[0].metadata.to_dict() == {'source': 'unit'}


def test_postgres_event_store_list_filters():
    now = datetime.datetime(2025, 1, 1)
    rows = [('1', 'orders', {'x': 1}, {'source': 'unit'}, now)]
    connection = FakeConnection(rows=rows)
    store = PostgresEventStore(connection, table='events')
    store.list_events(event_type=' orders ')

    select_query, params = connection.cursors[-1].executed[0]
    expected_query = append_where_clause(
        adapters_module._build_event_select_sql('events'),
        [build_where_equal('event_type', placeholder='%s')],
    )
    assert select_query == expected_query
    assert params == ('orders',)


def test_postgres_event_store_invalid_table():
    with pytest.raises(ValueError):
        PostgresEventStore(FakeConnection(), table='bad-table;')


def test_postgres_event_store_without_commit_or_close():
    event = new_event('orders', {'x': 1})

    class NoCloseCursor:
        def __init__(self, rows):
            self.rows = list(rows)
            self.executed = []

        def execute(self, query, params=None):
            self.executed.append((query, params))

        def fetchall(self):
            return list(self.rows)

    class NoCommitConnection:
        def __init__(self, rows=None):
            self.rows = list(rows or [])
            self.cursors = []

        def cursor(self):
            cursor = NoCloseCursor(self.rows)
            self.cursors.append(cursor)
            return cursor

    rows = [(event.event_id, event.event_type, {'x': 1}, {'source': 'unit'}, event.occurred_at)]
    connection = NoCommitConnection(rows=rows)
    store = PostgresEventStore(connection, table='events')
    store.append(event)
    events = store.list_events()
    assert events[0].event_id == event.event_id


def test_postgres_event_store_uses_existing_connection():
    connection = FakeConnection()
    store = postgres_event_store(connection=connection)
    store.close()
    assert connection.closed is False


def test_postgres_event_store_missing_connect():
    class NoConnectModule:
        pass

    with pytest.raises(AttributeError):
        postgres_event_store(psycopg_module=NoConnectModule)


def test_postgres_dependency_error_passthrough(monkeypatch):
    err = DependencyError('missing')
    monkeypatch.setattr(adapters_module, '_PSYCOPG', FakeOptional(err))
    with pytest.raises(DependencyError):
        postgres_event_store()


def test_postgres_dependency_error_wrapped(monkeypatch):
    monkeypatch.setattr(adapters_module, '_PSYCOPG', FakeOptional(RuntimeError('boom')))
    with pytest.raises(DependencyError) as excinfo:
        postgres_event_store()
    assert 'Failed to import psycopg2' in excinfo.value.message


def test_postgres_event_store_factory_closes_connection():
    store = postgres_event_store(psycopg_module=FakePsycopgModule, dsn='postgresql://local')
    store.close()
    assert FakePsycopgModule.last_connection.closed is True
    assert FakePsycopgModule.last_kwargs == {'dsn': 'postgresql://local'}
