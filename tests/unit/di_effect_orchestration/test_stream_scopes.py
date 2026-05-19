"""Tests for di_effect_orchestration.stream scope helpers."""

# ============================================================================
# Imports
# ============================================================================

import asyncio

import pytest

import di_effect_orchestration.stream.core as stream_core
from di_effect_foundation.runtime.map_backend import map_backend
from di_effect_orchestration.stream.core import StreamContext
from di_effect_orchestration.stream.core import stream_context_from_amqp_message
from di_effect_orchestration.stream.core import stream_context_from_headers
from di_effect_orchestration.stream.core import stream_context_from_kafka_message
from di_effect_orchestration.stream.core import stream_context_from_message
from di_effect_orchestration.stream.scope import get_stream_context
from di_effect_orchestration.stream.scope import stream_scope
from di_effect_orchestration.stream.scope import wrap_async_consumer
from di_effect_orchestration.stream.scope import wrap_consumer
from di_effect_stdlib.interop.headers import header_mapping_from

# ============================================================================
# Tests
# ============================================================================


def _asyncio_run(coro: object) -> object:
    runner = getattr(asyncio, 'run', None)
    if runner is not None:
        return runner(coro)
    loop = asyncio.new_event_loop()
    try:
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(coro)
    finally:
        loop.close()
        asyncio.set_event_loop(None)


def test_stream_context_normalization() -> None:
    context = StreamContext(
        stream=' kafka ',
        topic=' topic ',
        partition=1,
        offset=2,
        message_id=' msg ',
        correlation_id=' corr ',
        metadata={'region': 'us'},
    )

    assert context.stream == 'kafka'
    assert context.topic == 'topic'
    assert context.partition == 1
    assert context.offset == 2
    assert context.message_id == 'msg'
    assert context.correlation_id == 'corr'
    assert context.metadata == map_backend({'region': 'us'})


def test_stream_context_validation_errors() -> None:
    with pytest.raises(ValueError):
        StreamContext(stream=' ')
    with pytest.raises(ValueError):
        StreamContext(partition=-1)
    with pytest.raises(ValueError):
        StreamContext(offset='nope')


def test_stream_scope_binds_context() -> None:
    context = StreamContext(stream='kafka')

    with stream_scope(context):
        assert get_stream_context() is context

    assert get_stream_context() is None


def test_stream_scope_without_context() -> None:
    with stream_scope():
        assert get_stream_context() is None


def test_stream_context_from_headers() -> None:
    context = stream_context_from_headers(
        {
            'message-id': ' msg ',
            'Correlation-Id': ' corr ',
        },
        stream='kafka',
        topic='topic',
        partition=1,
        offset=2,
        metadata={'source': 'headers'},
    )

    assert context.stream == 'kafka'
    assert context.topic == 'topic'
    assert context.partition == 1
    assert context.offset == 2
    assert context.message_id == 'msg'
    assert context.correlation_id == 'corr'
    assert context.metadata == map_backend({'source': 'headers'})


def test_stream_context_from_headers_none() -> None:
    context = stream_context_from_headers(None)
    assert context.message_id is None
    assert context.correlation_id is None


def test_stream_context_from_headers_bytes_key() -> None:
    context = stream_context_from_headers({b'message-id': b'msg'})
    assert context.message_id == 'msg'


def test_stream_context_from_headers_invalid_value() -> None:
    with pytest.raises(TypeError):
        stream_context_from_headers({'message-id': 123})


def test_stream_context_from_headers_empty_value() -> None:
    context = stream_context_from_headers({'message-id': '  '})
    assert context.message_id is None


def test_stream_context_from_message() -> None:
    class Message:
        topic = 'topic'
        partition = 2
        offset = 9
        headers = [
            (b'message-id', b'msg'),
            (b'correlation-id', b'corr'),
        ]

    context = stream_context_from_message(Message(), stream='kafka')
    assert context.stream == 'kafka'
    assert context.topic == 'topic'
    assert context.partition == 2
    assert context.offset == 9
    assert context.message_id == 'msg'
    assert context.correlation_id == 'corr'


def test_stream_context_from_message_without_headers() -> None:
    class Message:
        topic = 'topic'
        partition = 1
        offset = 3

    context = stream_context_from_message(Message(), stream='kafka')
    assert context.message_id is None
    assert context.correlation_id is None


def test_stream_context_from_message_str_headers() -> None:
    class Message:
        topic = 'topic'
        partition = 0
        offset = 1
        headers = [
            ('message-id', 'msg'),
        ]

    context = stream_context_from_message(Message(), stream='kafka')
    assert context.message_id == 'msg'


def test_wrap_consumer() -> None:
    def handler(message: object) -> object:
        context = get_stream_context()
        return (message, context.stream if context else None)

    wrapped = wrap_consumer(
        handler,
        context_factory=lambda msg: StreamContext(stream='kafka', message_id=str(msg)),
    )

    result = wrapped(1)
    assert result == (1, 'kafka')


def test_wrap_consumer_without_context_factory() -> None:
    def handler(message: object) -> object:
        return get_stream_context()

    wrapped = wrap_consumer(handler)
    assert wrapped('msg') is None


def test_wrap_async_consumer() -> None:
    async def handler(message: object) -> object:
        context = get_stream_context()
        return (message, context.stream if context else None)

    wrapped = wrap_async_consumer(
        handler,
        context_factory=lambda msg: StreamContext(stream='kafka', message_id=str(msg)),
    )

    result = _asyncio_run(wrapped(2))
    assert result == (2, 'kafka')


def test_wrap_async_consumer_without_context_factory() -> None:
    async def handler(message: object) -> object:
        return get_stream_context()

    wrapped = wrap_async_consumer(handler)
    assert _asyncio_run(wrapped('msg')) is None


def test_headers_to_mapping_variants() -> None:
    class BadHeaders:
        def __iter__(self) -> object:
            return iter([1])

    assert header_mapping_from(None) is None
    assert header_mapping_from({'x': 'y'}) == {'x': 'y'}
    assert header_mapping_from([('x', 'y')]) == {'x': 'y'}
    assert header_mapping_from(BadHeaders()) is None


def test_get_attr_or_call_variants() -> None:
    class Sample:
        def __init__(self) -> None:
            self.value = 'x'

        def method(self) -> str:
            return 'y'

        def needs_arg(self, value: object) -> object:
            return value

    sample = Sample()
    assert stream_core._get_attr_or_call(sample, 'value') == 'x'
    assert stream_core._get_attr_or_call(sample, 'method') == 'y'
    result = stream_core._get_attr_or_call(sample, 'needs_arg')
    assert callable(result)
    assert result.__func__ is Sample.needs_arg


def test_stream_context_from_kafka_message_callables() -> None:
    class Message:
        def topic(self) -> str:
            return 'topic'

        def partition(self) -> int:
            return 1

        def offset(self) -> int:
            return 5

        def headers(self) -> object:
            return [
                (b'message-id', b'msg'),
                (b'correlation-id', b'corr'),
            ]

    context = stream_context_from_kafka_message(Message(), stream='kafka')
    assert context.stream == 'kafka'
    assert context.topic == 'topic'
    assert context.partition == 1
    assert context.offset == 5
    assert context.message_id == 'msg'
    assert context.correlation_id == 'corr'


def test_stream_context_from_amqp_message_overrides_headers() -> None:
    class Message:
        headers = {'message-id': 'header', 'correlation-id': 'h-corr'}
        message_id = 'attr'
        correlation_id = 'a-corr'
        exchange = 'ex'
        routing_key = 'rk'

    context = stream_context_from_amqp_message(Message(), metadata={'source': 'amqp'})
    assert context.stream == 'ex'
    assert context.topic == 'rk'
    assert context.message_id == 'attr'
    assert context.correlation_id == 'a-corr'
    assert context.metadata == map_backend({'source': 'amqp'})


def test_stream_context_from_amqp_message_fallback_to_headers() -> None:
    class Message:
        headers = {b'message-id': b'msg', b'correlation-id': b'corr'}

    context = stream_context_from_amqp_message(Message())
    assert context.message_id == 'msg'
    assert context.correlation_id == 'corr'
