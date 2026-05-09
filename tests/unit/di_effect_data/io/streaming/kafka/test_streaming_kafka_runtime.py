"""Tests for Kafka runtime helpers."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterator
from typing import Dict
from typing import List
from typing import Optional

import pytest

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_data.io.runtime.manager import IOManager
from di_effect_data.io.streaming.kafka.consumer import create_kafka_consumer
from di_effect_data.io.streaming.kafka.registration import register_kafka_io
from di_effect_data.io.streaming.kafka.source import read_kafka_source

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _Message:
    value: object
    key: object = b'k1'
    topic: str = 'orders'
    partition: int = 0
    offset: int = 1
    timestamp: object = 1_700_000_000_000


class _Consumer:
    def __init__(self, messages: List[_Message]) -> None:
        self._messages = list(messages)

    def poll(
        self,
        timeout_ms: int = 1000,
        max_records: int = 1000,
    ) -> Dict[None, List[_Message]]:
        del timeout_ms
        return {None: self._messages[:max_records]}


class _IterableConsumer:
    def __init__(self, messages: List[_Message]) -> None:
        self._messages = list(messages)

    def __iter__(self) -> Iterator[_Message]:
        return iter(self._messages)


# ============================================================================
# Tests
# ============================================================================


def test_create_kafka_consumer_errors() -> None:
    with pytest.raises(ValueError):
        create_kafka_consumer([])

    class _Driver:
        KafkaConsumer = None

    with pytest.raises(AttributeError):
        create_kafka_consumer(['orders'], module=_Driver())


def test_register_kafka_io_requires_manager() -> None:
    with pytest.raises(AttributeError):
        register_kafka_io(object())  # type: ignore[arg-type]


def test_register_kafka_io_reads(monkeypatch: pytest.MonkeyPatch) -> None:
    io_manager = IOManager()

    def _fake_read(
        metadata: Dict[str, object],
        module: Optional[object] = None,
    ) -> List[Dict[str, str]]:
        del metadata
        del module
        return [{'pk': '1', 'op': 'c', 'source_ts': '2026-01-01T00:00:00'}]

    monkeypatch.setattr(
        'di_effect_data.io.streaming.kafka.registration.read_kafka_source', _fake_read
    )
    register_kafka_io(io_manager)
    data = io_manager.read({'source.type': 'kafka'})
    assert data[0]['pk'] == '1'


def test_read_kafka_source_with_fake_consumer(monkeypatch: pytest.MonkeyPatch) -> None:
    meta = {
        'source.params': {
            'bootstrap_servers': 'localhost:9092',
            'topics': ['orders'],
            'max_messages': 1,
            'timeout_s': 0.1,
            'value.format': 'json',
        }
    }

    def _fake_consumer(*_args: object, **_kwargs: object) -> _Consumer:
        return _Consumer([_Message(b'{"pk":"1","op":"c","source_ts":"2026-01-01T00:00:00"}')])

    monkeypatch.setattr(
        'di_effect_data.io.streaming.kafka.source.create_kafka_consumer',
        _fake_consumer,
    )
    events = read_kafka_source(meta)
    assert events[0]['pk'] == '1'


def test_read_kafka_source_dependency_error(monkeypatch: pytest.MonkeyPatch) -> None:
    meta = {
        'source.params': {
            'bootstrap_servers': 'localhost:9092',
            'topics': ['orders'],
        }
    }

    def _fail(*_args: object, **_kwargs: object) -> object:
        raise RuntimeError('no kafka')

    monkeypatch.setattr('di_effect_data.io.streaming.kafka.source.create_kafka_consumer', _fail)
    with pytest.raises(DependencyError):
        read_kafka_source(meta)


def test_collect_messages_iterable_consumer(monkeypatch: pytest.MonkeyPatch) -> None:
    meta = {
        'source.params': {
            'bootstrap_servers': 'localhost:9092',
            'topics': ['orders'],
            'max_messages': 2,
        }
    }

    def _fake_consumer(*_args: object, **_kwargs: object) -> _IterableConsumer:
        return _IterableConsumer(
            [_Message(b'{"pk":"1"}'), _Message(b'{"pk":"2"}'), _Message(b'{"pk":"3"}')]
        )

    monkeypatch.setattr(
        'di_effect_data.io.streaming.kafka.source.create_kafka_consumer',
        _fake_consumer,
    )
    events = read_kafka_source(meta)
    assert len(events) == 2


def test_collect_messages_iterable_consumer_no_break(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    meta = {
        'source.params': {
            'bootstrap_servers': 'localhost:9092',
            'topics': ['orders'],
            'max_messages': 5,
        }
    }

    def _fake_consumer(*_args: object, **_kwargs: object) -> _IterableConsumer:
        return _IterableConsumer([_Message(b'{"pk":"1"}'), _Message(b'{"pk":"2"}')])

    monkeypatch.setattr(
        'di_effect_data.io.streaming.kafka.source.create_kafka_consumer',
        _fake_consumer,
    )
    events = read_kafka_source(meta)
    assert len(events) == 2


def test_collect_messages_poll_non_mapping(monkeypatch: pytest.MonkeyPatch) -> None:
    meta = {
        'source.params': {
            'bootstrap_servers': 'localhost:9092',
            'topics': ['orders'],
        }
    }

    class _PollConsumer:
        def poll(self, timeout_ms: int = 1000, max_records: int = 1000) -> List[object]:
            del timeout_ms
            del max_records
            return []

    monkeypatch.setattr(
        'di_effect_data.io.streaming.kafka.source.create_kafka_consumer',
        lambda *_args, **_kwargs: _PollConsumer(),
    )
    events = read_kafka_source(meta)
    assert events == []
