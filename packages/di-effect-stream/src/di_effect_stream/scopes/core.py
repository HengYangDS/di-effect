"""Stream context builders for messaging integrations.

Responsibility: Build StreamContext instances from headers or message objects.
Usage: Use to derive context for stream message handling.
Boundary: No scope binding or handler wrapping.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Mapping
from typing import Optional

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_core.collections.pmap import PMap
from di_effect_core.collections.pmap import pmap
from di_effect_core.collections.pmap import to_pmap
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_stdlib.headers import coerce_header_value
from di_effect_stdlib.headers import find_header_value
from di_effect_stdlib.headers import header_mapping_from

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_STREAM_KEY',
    'DEFAULT_MESSAGE_ID_HEADER',
    'DEFAULT_CORRELATION_ID_HEADER',
    'StreamContext',
    'stream_context_from_headers',
    'stream_context_from_message',
    'stream_context_from_kafka_message',
    'stream_context_from_amqp_message',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_STREAM_KEY = 'stream.message'
DEFAULT_MESSAGE_ID_HEADER = 'message-id'
DEFAULT_CORRELATION_ID_HEADER = 'correlation-id'

# ============================================================================
# Public API
# ============================================================================


@frozen
class StreamContext:
    """Minimal stream context for message-based integrations."""

    stream: Optional[str] = None
    topic: Optional[str] = None
    partition: Optional[int] = None
    offset: Optional[int] = None
    message_id: Optional[str] = None
    correlation_id: Optional[str] = None
    metadata: PMap[str, object] = field(factory=pmap, converter=to_pmap)

    def __attrs_post_init__(self) -> None:
        """Normalize identifiers and validate offsets after initialization."""
        if self.stream is not None:
            stream = normalize_non_empty_str(self.stream, field='stream')
            object.__setattr__(self, 'stream', stream)
        if self.topic is not None:
            topic = normalize_non_empty_str(self.topic, field='topic')
            object.__setattr__(self, 'topic', topic)
        if self.message_id is not None:
            message_id = normalize_non_empty_str(self.message_id, field='message_id')
            object.__setattr__(self, 'message_id', message_id)
        if self.correlation_id is not None:
            correlation_id = normalize_non_empty_str(self.correlation_id, field='correlation_id')
            object.__setattr__(self, 'correlation_id', correlation_id)
        if self.partition is not None and (
            not isinstance(self.partition, int) or self.partition < 0
        ):
            raise ValueError('partition must be a non-negative int')
        if self.offset is not None and (not isinstance(self.offset, int) or self.offset < 0):
            raise ValueError('offset must be a non-negative int')


def stream_context_from_headers(
    headers: Optional[Mapping[object, Any]],
    *,
    stream: Optional[str] = None,
    topic: Optional[str] = None,
    partition: Optional[int] = None,
    offset: Optional[int] = None,
    message_id_header: str = DEFAULT_MESSAGE_ID_HEADER,
    correlation_id_header: str = DEFAULT_CORRELATION_ID_HEADER,
    metadata: Optional[Mapping[str, object]] = None,
) -> StreamContext:
    """Build a StreamContext from a header mapping."""
    message_id = coerce_header_value(
        find_header_value(headers, message_id_header),
        field='message_id',
    )
    correlation_id = coerce_header_value(
        find_header_value(headers, correlation_id_header),
        field='correlation_id',
    )
    return StreamContext(
        stream=stream,
        topic=topic,
        partition=partition,
        offset=offset,
        message_id=message_id,
        correlation_id=correlation_id,
        metadata=metadata or {},
    )


def stream_context_from_message(
    message: Any,
    *,
    stream: Optional[str] = None,
    message_id_header: str = DEFAULT_MESSAGE_ID_HEADER,
    correlation_id_header: str = DEFAULT_CORRELATION_ID_HEADER,
    metadata: Optional[Mapping[str, object]] = None,
) -> StreamContext:
    """Build a StreamContext from a message object."""
    topic = getattr(message, 'topic', None)
    partition = getattr(message, 'partition', None)
    offset = getattr(message, 'offset', None)
    raw_headers = getattr(message, 'headers', None)
    headers_map = header_mapping_from(raw_headers)
    return stream_context_from_headers(
        headers_map,
        stream=stream,
        topic=topic,
        partition=partition,
        offset=offset,
        message_id_header=message_id_header,
        correlation_id_header=correlation_id_header,
        metadata=metadata,
    )


def stream_context_from_kafka_message(
    message: Any,
    *,
    stream: Optional[str] = None,
    message_id_header: str = DEFAULT_MESSAGE_ID_HEADER,
    correlation_id_header: str = DEFAULT_CORRELATION_ID_HEADER,
    metadata: Optional[Mapping[str, object]] = None,
) -> StreamContext:
    """Build a StreamContext from a Kafka message (aiokafka/confluent)."""
    topic = _get_attr_or_call(message, 'topic')
    partition = _get_attr_or_call(message, 'partition')
    offset = _get_attr_or_call(message, 'offset')
    headers_map = header_mapping_from(_get_attr_or_call(message, 'headers'))
    return stream_context_from_headers(
        headers_map,
        stream=stream,
        topic=topic,
        partition=partition,
        offset=offset,
        message_id_header=message_id_header,
        correlation_id_header=correlation_id_header,
        metadata=metadata,
    )


def stream_context_from_amqp_message(
    message: Any,
    *,
    stream: Optional[str] = None,
    message_id_header: str = DEFAULT_MESSAGE_ID_HEADER,
    correlation_id_header: str = DEFAULT_CORRELATION_ID_HEADER,
    metadata: Optional[Mapping[str, object]] = None,
) -> StreamContext:
    """Build a StreamContext from an AMQP message (RabbitMQ)."""
    headers_map = header_mapping_from(_get_attr_or_call(message, 'headers'))
    effective_stream = stream or _get_attr_or_call(message, 'exchange')
    topic = _get_attr_or_call(message, 'routing_key')
    base = stream_context_from_headers(
        headers_map,
        stream=effective_stream,
        topic=topic,
        message_id_header=message_id_header,
        correlation_id_header=correlation_id_header,
        metadata=metadata,
    )
    message_id = (
        coerce_header_value(
            _get_attr_or_call(message, 'message_id'),
            field='message_id',
        )
        or base.message_id
    )
    correlation_id = (
        coerce_header_value(
            _get_attr_or_call(message, 'correlation_id'),
            field='correlation_id',
        )
        or base.correlation_id
    )
    return StreamContext(
        stream=base.stream,
        topic=base.topic,
        partition=base.partition,
        offset=base.offset,
        message_id=message_id,
        correlation_id=correlation_id,
        metadata=metadata if metadata is not None else base.metadata,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _get_attr_or_call(obj: Any, name: str) -> Any:
    """Return attr or call."""
    value = getattr(obj, name, None)
    if callable(value):
        try:
            return value()
        except TypeError:
            return value
    return value
