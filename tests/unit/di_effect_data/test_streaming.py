"""Tests for streaming helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.exceptions.optional import DependencyError
from di_effect_data.io_runtime import IOManager
from di_effect_data.streaming import KafkaSourceConfig
from di_effect_data.streaming import build_kafka_events
from di_effect_data.streaming import create_kafka_consumer
from di_effect_data.streaming import kafka_source_step
from di_effect_data.streaming import parse_kafka_source_config
from di_effect_data.streaming import read_kafka_source
from di_effect_data.streaming import register_kafka_io

# ============================================================================
# Helpers
# ============================================================================


class _Message:
    def __init__(
        self, value, key=b'k1', topic='orders', partition=0, offset=1, timestamp=1_700_000_000_000
    ):
        self.value = value
        self.key = key
        self.topic = topic
        self.partition = partition
        self.offset = offset
        self.timestamp = timestamp


class _Consumer:
    def __init__(self, messages):
        self._messages = list(messages)

    def poll(self, timeout_ms=1000, max_records=1000):
        return {None: self._messages[:max_records]}


class _IterableConsumer:
    def __init__(self, messages):
        self._messages = list(messages)

    def __iter__(self):
        return iter(self._messages)


# ============================================================================
# Tests
# ============================================================================


def test_parse_kafka_source_config_from_params():
    meta = {
        'source.params': {
            'bootstrap_servers': 'localhost:9092',
            'topics': ['orders'],
            'max_messages': 5,
            'timeout_s': 0.5,
            'value.format': 'json',
        }
    }
    config = parse_kafka_source_config(meta)
    assert config.bootstrap_servers == 'localhost:9092'
    assert config.topics == ('orders',)
    assert config.max_messages == 5
    assert config.timeout_s == 0.5
    assert config.value_format == 'json'


def test_parse_kafka_source_config_errors():
    with pytest.raises(ValueError):
        parse_kafka_source_config({'source.params': {'bootstrap_servers': 'x'}})
    with pytest.raises(ValueError):
        parse_kafka_source_config({'source.params': {'topics': ['orders']}})
    with pytest.raises(TypeError):
        parse_kafka_source_config({'source.params': 'bad'})  # type: ignore[arg-type]


def test_parse_kafka_source_config_from_uri():
    meta = {
        'source.uri': 'kafka://localhost:9092/orders',
        'source.params': {},
    }
    config = parse_kafka_source_config(meta)
    assert config.bootstrap_servers == 'localhost:9092'
    assert config.topics == ('orders',)


def test_build_kafka_events_json_auto():
    messages = [
        _Message(b'{"pk":"1","op":"c","source_ts":"2026-01-01T00:00:00","payload":{"x":1}}')
    ]
    events = build_kafka_events(messages, value_format='auto')
    assert events[0]['pk'] == '1'
    assert events[0]['op'] == 'c'
    assert events[0]['kafka.topic'] == 'orders'


def test_build_kafka_events_non_json_payload():
    messages = [_Message(b'hello')]
    events = build_kafka_events(messages, value_format='auto')
    assert events[0]['payload'] == 'hello'
    assert events[0]['op'] == 'c'


def test_parse_kafka_source_config_from_uri_query_param():
    meta = {
        'source.uri': 'kafka://localhost:9092?topic=orders',
        'source.params': None,
    }
    config = parse_kafka_source_config(meta)
    assert config.bootstrap_servers == 'localhost:9092'
    assert config.topics == ('orders',)


def test_parse_kafka_source_config_from_uri_topics_query():
    meta = {
        'source.uri': 'kafka://localhost:9092?topics=orders,events',
        'source.params': {},
    }
    config = parse_kafka_source_config(meta)
    assert config.topics == ('orders', 'events')


def test_parse_kafka_source_config_uri_query_without_topics():
    meta = {
        'source.uri': 'kafka://localhost:9092?foo=bar',
        'source.params': {
            'topics': ['orders'],
        },
    }
    config = parse_kafka_source_config(meta)
    assert config.topics == ('orders',)


def test_parse_kafka_source_config_uri_without_scheme():
    meta = {
        'source.uri': 'localhost:9092',
        'source.params': {
            'topics': ['orders'],
        },
    }
    config = parse_kafka_source_config(meta)
    assert config.bootstrap_servers == 'localhost:9092'


def test_parse_kafka_source_config_non_kafka_scheme():
    meta = {
        'source.uri': 'http://localhost:9092',
        'source.params': {
            'topics': ['orders'],
        },
    }
    config = parse_kafka_source_config(meta)
    assert config.bootstrap_servers == 'http://localhost:9092'


def test_parse_kafka_source_config_timeout_ms():
    meta = {
        'source.params': {
            'bootstrap_servers': 'localhost:9092',
            'topics': 'orders',
            'timeout_ms': 250,
        }
    }
    config = parse_kafka_source_config(meta)
    assert config.timeout_s == 0.25


def test_parse_kafka_source_config_invalid_metadata_type():
    with pytest.raises(TypeError):
        parse_kafka_source_config(['bad'])  # type: ignore[arg-type]


def test_parse_kafka_source_config_rejects_empty_topics():
    meta = {
        'source.params': {
            'bootstrap_servers': 'localhost:9092',
            'topics': '',
        }
    }
    with pytest.raises(ValueError):
        parse_kafka_source_config(meta)


def test_parse_kafka_source_config_rejects_invalid_topics_type():
    meta = {
        'source.params': {
            'bootstrap_servers': 'localhost:9092',
            'topics': 123,
        }
    }
    with pytest.raises(TypeError):
        parse_kafka_source_config(meta)


def test_parse_kafka_source_config_rejects_empty_topics_list():
    meta = {
        'source.params': {
            'bootstrap_servers': 'localhost:9092',
            'topics': [],
        }
    }
    with pytest.raises(ValueError):
        parse_kafka_source_config(meta)


def test_kafka_source_config_validation_errors():
    with pytest.raises(ValueError):
        KafkaSourceConfig(topics=(), bootstrap_servers='localhost:9092')
    with pytest.raises(ValueError):
        KafkaSourceConfig(topics=('orders',), bootstrap_servers='localhost:9092', max_messages=0)
    with pytest.raises(ValueError):
        KafkaSourceConfig(topics=('orders',), bootstrap_servers='localhost:9092', timeout_s=-1.0)

    config = KafkaSourceConfig(
        topics=('orders',),
        bootstrap_servers='localhost:9092',
        group_id='group-1',
    )
    assert config.group_id == 'group-1'


def test_create_kafka_consumer_errors():
    with pytest.raises(ValueError):
        create_kafka_consumer([])

    class _Driver:
        KafkaConsumer = None

    with pytest.raises(AttributeError):
        create_kafka_consumer(['orders'], module=_Driver())


def test_build_kafka_events_text_format():
    messages = [_Message(b'hello')]
    events = build_kafka_events(messages, value_format='text')
    assert events[0]['payload'] == 'hello'


def test_build_kafka_events_invalid_json_falls_back():
    messages = [_Message(b'{bad json')]
    events = build_kafka_events(messages, value_format='auto')
    assert events[0]['payload'] == '{bad json'


def test_build_kafka_events_auto_non_string_payload():
    messages = [_Message(123)]
    events = build_kafka_events(messages, value_format='auto')
    assert events[0]['payload'] == 123


def test_build_kafka_events_parses_json():
    messages = [_Message('{"pk":"1","value":2}')]
    events = build_kafka_events(messages, value_format='json')
    assert events[0]['pk'] == '1'
    assert events[0]['value'] == 2


def test_build_kafka_events_json_mapping_payload():
    messages = [_Message({'pk': '1', 'value': 3})]
    events = build_kafka_events(messages, value_format='json')
    assert events[0]['pk'] == '1'
    assert events[0]['value'] == 3


def test_kafka_event_metadata_fields():
    message = _Message(b'hello', key=42, timestamp=1_700_000_000_000)
    message.headers = [('k', b'v')]
    events = build_kafka_events([message], value_format='text')
    event = events[0]
    assert event['pk'] == '42'
    assert event['op'] == 'c'
    assert event['source_ts'] == '2023-11-14T22:13:20'
    assert event['kafka.headers'] == [('k', b'v')]


def test_kafka_event_no_timestamp():
    message = _Message(b'hello', timestamp='bad')
    events = build_kafka_events([message], value_format='text')
    event = events[0]
    assert 'source_ts' not in event


def test_kafka_event_missing_timestamp():
    message = _Message(b'hello', timestamp=None)
    events = build_kafka_events([message], value_format='text')
    assert 'source_ts' not in events[0]


def test_kafka_event_without_key():
    message = _Message('{"value": 1}')
    message.key = None
    events = build_kafka_events([message], value_format='json')
    assert 'pk' not in events[0]


def test_build_kafka_events_unknown_format_passthrough():
    messages = [_Message(b'hello')]
    events = build_kafka_events(messages, value_format='binary')
    assert events[0]['payload'] == 'hello'


def test_kafka_source_step_builds_metadata():
    step = kafka_source_step(
        name='ingest',
        topics=['orders'],
        bootstrap_servers='localhost:9092',
        outputs=('ds://stream/orders',),
    )
    assert step.metadata['source.params']['topics'] == ['orders']
    assert step.metadata['source.params']['bootstrap_servers'] == 'localhost:9092'


def test_kafka_source_step_with_group_and_metadata():
    step = kafka_source_step(
        name='ingest',
        topics=['orders'],
        bootstrap_servers='localhost:9092',
        group_id='group-1',
        metadata={'x': 1},
    )
    assert step.metadata['source.params']['group_id'] == 'group-1'
    assert step.metadata['x'] == 1


def test_register_kafka_io_requires_manager():
    with pytest.raises(AttributeError):
        register_kafka_io(object())  # type: ignore[arg-type]


def test_register_kafka_io_reads(monkeypatch):
    io_manager = IOManager()

    def _fake_read(meta, module=None):
        return [{'pk': '1', 'op': 'c', 'source_ts': '2026-01-01T00:00:00'}]

    monkeypatch.setattr('di_effect_data.streaming.read_kafka_source', _fake_read)
    register_kafka_io(io_manager)
    data = io_manager.read({'source.type': 'kafka'})
    assert data[0]['pk'] == '1'


def test_read_kafka_source_with_fake_consumer(monkeypatch):
    meta = {
        'source.params': {
            'bootstrap_servers': 'localhost:9092',
            'topics': ['orders'],
            'max_messages': 1,
            'timeout_s': 0.1,
            'value.format': 'json',
        }
    }

    def _fake_consumer(*args, **kwargs):
        return _Consumer([_Message(b'{"pk":"1","op":"c","source_ts":"2026-01-01T00:00:00"}')])

    monkeypatch.setattr('di_effect_data.streaming.create_kafka_consumer', _fake_consumer)
    events = read_kafka_source(meta)
    assert events[0]['pk'] == '1'


def test_read_kafka_source_dependency_error(monkeypatch):
    meta = {
        'source.params': {
            'bootstrap_servers': 'localhost:9092',
            'topics': ['orders'],
        }
    }

    def _fail(*args, **kwargs):
        raise RuntimeError('no kafka')

    monkeypatch.setattr('di_effect_data.streaming.create_kafka_consumer', _fail)
    with pytest.raises(DependencyError):
        read_kafka_source(meta)


def test_collect_messages_iterable_consumer(monkeypatch):
    meta = {
        'source.params': {
            'bootstrap_servers': 'localhost:9092',
            'topics': ['orders'],
            'max_messages': 2,
        }
    }

    def _fake_consumer(*args, **kwargs):
        return _IterableConsumer(
            [_Message(b'{"pk":"1"}'), _Message(b'{"pk":"2"}'), _Message(b'{"pk":"3"}')]
        )

    monkeypatch.setattr('di_effect_data.streaming.create_kafka_consumer', _fake_consumer)
    events = read_kafka_source(meta)
    assert len(events) == 2


def test_collect_messages_iterable_consumer_no_break(monkeypatch):
    meta = {
        'source.params': {
            'bootstrap_servers': 'localhost:9092',
            'topics': ['orders'],
            'max_messages': 5,
        }
    }

    def _fake_consumer(*args, **kwargs):
        return _IterableConsumer([_Message(b'{"pk":"1"}'), _Message(b'{"pk":"2"}')])

    monkeypatch.setattr('di_effect_data.streaming.create_kafka_consumer', _fake_consumer)
    events = read_kafka_source(meta)
    assert len(events) == 2


def test_collect_messages_poll_non_mapping(monkeypatch):
    meta = {
        'source.params': {
            'bootstrap_servers': 'localhost:9092',
            'topics': ['orders'],
        }
    }

    class _PollConsumer:
        def poll(self, timeout_ms=1000, max_records=1000):
            return []

    monkeypatch.setattr(
        'di_effect_data.streaming.create_kafka_consumer', lambda *args, **kwargs: _PollConsumer()
    )
    events = read_kafka_source(meta)
    assert events == []


def test_kafka_message_poll_collects():
    messages = [_Message(b'{"pk":"1"}'), _Message(b'{"pk":"2"}')]
    events = build_kafka_events(messages, value_format='json')
    assert len(events) == 2
