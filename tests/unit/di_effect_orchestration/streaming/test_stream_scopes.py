"""Tests for di_effect_orchestration.streaming.scopes."""

# ============================================================================
# Imports
# ============================================================================

import pytest
from pyrsistent import pmap

import di_effect_orchestration.streaming.scopes.core as stream_core
from di_effect_stdlib.headers import header_mapping_from
from di_effect_orchestration.streaming.scopes.core import StreamContext
from di_effect_orchestration.streaming.scopes.core import stream_context_from_amqp_message
from di_effect_orchestration.streaming.scopes.core import stream_context_from_headers
from di_effect_orchestration.streaming.scopes.core import stream_context_from_kafka_message
from di_effect_orchestration.streaming.scopes.core import stream_context_from_message
from di_effect_orchestration.streaming.scopes.scope import get_stream_context
from di_effect_orchestration.streaming.scopes.scope import stream_scope
from di_effect_orchestration.streaming.scopes.scope import wrap_async_consumer
from di_effect_orchestration.streaming.scopes.scope import wrap_consumer

# ============================================================================
# Tests
# ============================================================================


def test_stream_context_normalization():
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
    assert context.metadata == pmap({'region': 'us'})


def test_stream_context_validation_errors():
    with pytest.raises(ValueError):
        StreamContext(stream=' ')
    with pytest.raises(ValueError):
        StreamContext(partition=-1)
    with pytest.raises(ValueError):
        StreamContext(offset='nope')


def test_stream_scope_binds_context():
    context = StreamContext(stream='kafka')

    with stream_scope(context):
        assert get_stream_context() is context

    assert get_stream_context() is None


def test_stream_scope_without_context():
    with stream_scope():
        assert get_stream_context() is None


def test_stream_context_from_headers():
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
    assert context.metadata == pmap({'source': 'headers'})


def test_stream_context_from_headers_none():
    context = stream_context_from_headers(None)
    assert context.message_id is None
    assert context.correlation_id is None


def test_stream_context_from_headers_bytes_key():
    context = stream_context_from_headers({b'message-id': b'msg'})
    assert context.message_id == 'msg'


def test_stream_context_from_headers_invalid_value():
    with pytest.raises(TypeError):
        stream_context_from_headers({'message-id': 123})


def test_stream_context_from_headers_empty_value():
    context = stream_context_from_headers({'message-id': '  '})
    assert context.message_id is None


def test_stream_context_from_message():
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


def test_stream_context_from_message_without_headers():
    class Message:
        topic = 'topic'
        partition = 1
        offset = 3

    context = stream_context_from_message(Message(), stream='kafka')
    assert context.message_id is None
    assert context.correlation_id is None


def test_stream_context_from_message_str_headers():
    class Message:
        topic = 'topic'
        partition = 0
        offset = 1
        headers = [
            ('message-id', 'msg'),
        ]

    context = stream_context_from_message(Message(), stream='kafka')
    assert context.message_id == 'msg'


def test_wrap_consumer():
    def handler(message):
        context = get_stream_context()
        return (message, context.stream if context else None)

    wrapped = wrap_consumer(
        handler,
        context_factory=lambda msg: StreamContext(stream='kafka', message_id=str(msg)),
    )

    result = wrapped(1)
    assert result == (1, 'kafka')


def test_wrap_consumer_without_context_factory():
    def handler(message):
        return get_stream_context()

    wrapped = wrap_consumer(handler)
    assert wrapped('msg') is None


@pytest.mark.asyncio
async def test_wrap_async_consumer():
    async def handler(message):
        context = get_stream_context()
        return (message, context.stream if context else None)

    wrapped = wrap_async_consumer(
        handler,
        context_factory=lambda msg: StreamContext(stream='kafka', message_id=str(msg)),
    )

    result = await wrapped(2)
    assert result == (2, 'kafka')


@pytest.mark.asyncio
async def test_wrap_async_consumer_without_context_factory():
    async def handler(message):
        return get_stream_context()

    wrapped = wrap_async_consumer(handler)
    assert await wrapped('msg') is None


def test_headers_to_mapping_variants():
    class BadHeaders:
        def __iter__(self):
            return iter([1])

    assert header_mapping_from(None) is None
    assert header_mapping_from({'x': 'y'}) == {'x': 'y'}
    assert header_mapping_from([('x', 'y')]) == {'x': 'y'}
    assert header_mapping_from(BadHeaders()) is None


def test_get_attr_or_call_variants():
    class Sample:
        def __init__(self):
            self.value = 'x'

        def method(self):
            return 'y'

        def needs_arg(self, value):
            return value

    sample = Sample()
    assert stream_core._get_attr_or_call(sample, 'value') == 'x'
    assert stream_core._get_attr_or_call(sample, 'method') == 'y'
    result = stream_core._get_attr_or_call(sample, 'needs_arg')
    assert callable(result)
    assert result.__func__ is Sample.needs_arg


def test_stream_context_from_kafka_message_callables():
    class Message:
        def topic(self):
            return 'topic'

        def partition(self):
            return 1

        def offset(self):
            return 5

        def headers(self):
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


def test_stream_context_from_amqp_message_overrides_headers():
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
    assert context.metadata == pmap({'source': 'amqp'})


def test_stream_context_from_amqp_message_fallback_to_headers():
    class Message:
        headers = {b'message-id': b'msg', b'correlation-id': b'corr'}

    context = stream_context_from_amqp_message(Message())
    assert context.message_id == 'msg'
    assert context.correlation_id == 'corr'
