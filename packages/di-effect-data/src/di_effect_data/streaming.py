"""Streaming ingestion helpers.

Responsibility: Define helpers for micro-batch and streaming specs.
Usage: Use when modeling streaming inputs in pipelines.
Boundary: Does not run consumers or brokers.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timezone
from typing import Any
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_core.exceptions.optional import DependencyError
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import require_callable
from di_effect_data.io_runtime import IOManager
from di_effect_data.pipeline.spec.core import StepSpec
from di_effect_data.pipeline.steps import extract_step

# ============================================================================
# Dependency Guard
# ============================================================================

_KAFKA = optional('kafka-python', import_path='kafka')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'KafkaSourceConfig',
    'build_kafka_events',
    'create_kafka_consumer',
    'kafka_source_step',
    'parse_kafka_source_config',
    'read_kafka_source',
    'register_kafka_io',
]

# ============================================================================
# Types and Constants
# ============================================================================

Metadata = Mapping[str, object]
Event = Dict[str, object]
EventList = List[Event]

# ============================================================================
# Public API
# ============================================================================


@frozen
class KafkaSourceConfig:
    """Normalized Kafka source config.

    Attributes:
        topics (Tuple[str, ...]): Kafka topics to subscribe to.
        bootstrap_servers (str): Broker bootstrap servers.
        group_id (Optional[str]): Optional consumer group identifier.
        max_messages (int): Maximum messages to collect in one batch.
        timeout_s (float): Consumer timeout in seconds.
        value_format (str): Payload decoding format hint.
    """

    topics: Tuple[str, ...]
    bootstrap_servers: str
    group_id: Optional[str] = None
    max_messages: int = 1000
    timeout_s: float = 1.0
    value_format: str = 'auto'

    def __attrs_post_init__(self) -> None:
        """Normalize Kafka source config fields.

        Raises:
            ValueError: When required fields are missing or invalid.
        """
        if not self.topics:
            raise ValueError('topics must be non-empty')
        for topic in self.topics:
            normalize_non_empty_str(topic, field='topic')
        normalize_non_empty_str(self.bootstrap_servers, field='bootstrap_servers')
        if self.group_id is not None:
            normalize_non_empty_str(self.group_id, field='group_id')
        if self.max_messages <= 0:
            raise ValueError('max_messages must be positive')
        if self.timeout_s < 0:
            raise ValueError('timeout_s must be non-negative')


def parse_kafka_source_config(metadata: Metadata) -> KafkaSourceConfig:
    """Parse metadata into a KafkaSourceConfig.

    Args:
        metadata (Metadata): Source metadata mapping.

    Returns:
        KafkaSourceConfig: Normalized KafkaSourceConfig instance.

    Raises:
        TypeError: When metadata or params are invalid.
        ValueError: When required Kafka parameters are missing.
    """
    if not isinstance(metadata, Mapping):
        raise TypeError('metadata must be a mapping')
    params = metadata.get('source.params')
    if params is None:
        params = {}
    if not isinstance(params, Mapping):
        raise TypeError('source.params must be a mapping')

    bootstrap = params.get('bootstrap_servers')
    topics_value = params.get('topics')
    uri = metadata.get('source.uri')
    if uri and not bootstrap:
        bootstrap, parsed_topics = _parse_kafka_uri(str(uri))
        if topics_value is None and parsed_topics:
            topics_value = parsed_topics

    if not bootstrap:
        raise ValueError('kafka bootstrap_servers is required')
    if topics_value is None:
        raise ValueError('kafka topics are required')
    topics = _parse_topics(topics_value)

    group_id = params.get('group_id')
    max_messages = int(params.get('max_messages', 1000))
    timeout_ms = params.get('timeout_ms', 1000)
    timeout_s = float(params.get('timeout_s', timeout_ms / 1000.0))
    value_format = str(params.get('value.format') or params.get('value_format') or 'auto').lower()
    return KafkaSourceConfig(
        topics=topics,
        bootstrap_servers=str(bootstrap),
        group_id=str(group_id) if group_id is not None else None,
        max_messages=max_messages,
        timeout_s=timeout_s,
        value_format=value_format,
    )


def create_kafka_consumer(
    topics: Iterable[str],
    *,
    module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a Kafka consumer for the given topics.

    Args:
        topics (Iterable[str]): Iterable of topic names.
        module (Optional[object]): Optional kafka-python module override.
        **kwargs (Any): Additional KafkaConsumer keyword arguments.

    Returns:
        Any: KafkaConsumer instance.

    Raises:
        ValueError: When topics are empty.
    """
    topics_list = [normalize_non_empty_str(topic, field='topic') for topic in topics]
    if not topics_list:
        raise ValueError('topics must be non-empty')
    driver = module or _KAFKA.require('kafka')
    consumer_class = getattr(driver, 'KafkaConsumer', None)
    consumer_class = require_callable(consumer_class, message='kafka KafkaConsumer not found')
    return consumer_class(*topics_list, **kwargs)


def build_kafka_events(messages: Iterable[Any], *, value_format: str = 'auto') -> EventList:
    """Convert Kafka messages to event dicts.

    Args:
        messages (Iterable[Any]): Iterable of Kafka messages.
        value_format (str): Payload format hint ('auto', 'json', 'text').

    Returns:
        EventList: List of normalized event dictionaries.
    """
    return [_event_from_message(message, value_format=value_format) for message in messages]


def read_kafka_source(
    metadata: Metadata,
    *,
    module: Optional[object] = None,
) -> EventList:
    """Read Kafka events using source metadata.

    Args:
        metadata (Metadata): Source metadata mapping.
        module (Optional[object]): Optional kafka-python module override.

    Returns:
        EventList: List of normalized event dictionaries.

    Raises:
        DependencyError: When the Kafka consumer cannot be created.
    """
    config = parse_kafka_source_config(metadata)
    try:
        consumer = create_kafka_consumer(
            config.topics,
            module=module,
            bootstrap_servers=config.bootstrap_servers,
            group_id=config.group_id,
            consumer_timeout_ms=int(config.timeout_s * 1000),
        )
    except (DependencyError, AttributeError, RuntimeError, TypeError, ValueError) as exc:
        raise DependencyError('kafka consumer unavailable') from exc
    messages = _collect_messages(
        consumer,
        max_messages=config.max_messages,
        timeout_s=config.timeout_s,
    )
    return build_kafka_events(messages, value_format=config.value_format)


def register_kafka_io(io_manager: IOManager, *, module: Optional[object] = None) -> None:
    """Register a Kafka source handler with an IOManager.

    Args:
        io_manager (IOManager): IOManager to register with.
        module (Optional[object]): Optional kafka-python module override.

    Raises:
        AttributeError: When io_manager lacks register_source.
    """
    message = 'io_manager must support register_source'
    try:
        register_source = require_callable(
            getattr(io_manager, 'register_source', None),
            message=message,
        )
    except AttributeError as exc:
        raise AttributeError(message) from exc

    def _read(meta: Metadata) -> EventList:
        return read_kafka_source(meta, module=module)

    register_source('kafka', _read)


def kafka_source_step(
    *,
    name: str,
    topics: Sequence[str],
    bootstrap_servers: str,
    outputs: Optional[Sequence[str]] = None,
    group_id: Optional[str] = None,
    max_messages: int = 1000,
    timeout_s: float = 1.0,
    value_format: str = 'auto',
    metadata: Optional[Metadata] = None,
) -> StepSpec:
    """Build a Kafka source StepSpec.

    Args:
        name (str): Step name.
        topics (Sequence[str]): Kafka topic list.
        bootstrap_servers (str): Kafka bootstrap servers.
        outputs (Optional[Sequence[str]]): Optional output dataset names.
        group_id (Optional[str]): Optional consumer group id.
        max_messages (int): Maximum messages to read per batch.
        timeout_s (float): Consumer timeout in seconds.
        value_format (str): Payload format hint ('auto', 'json', 'text').
        metadata (Optional[Metadata]): Optional additional metadata.

    Returns:
        StepSpec: StepSpec configured for Kafka ingestion.
    """
    source = {
        'source.type': 'kafka',
        'source.uri': bootstrap_servers,
    }
    params = {
        'bootstrap_servers': bootstrap_servers,
        'topics': list(topics),
        'max_messages': max_messages,
        'timeout_s': timeout_s,
        'value.format': value_format,
    }
    if group_id is not None:
        params['group_id'] = group_id
    merged: Dict[str, object] = {'source.params': params}
    if metadata:
        merged.update(metadata)
    return extract_step(
        name=name,
        source=source,
        outputs=outputs,
        metadata=merged,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_topics(value: object) -> Tuple[str, ...]:
    """Parse topics.

    Args:
        value (object): Topic collection or comma-separated topic string.

    Returns:
        Tuple[str, ...]: Normalized topic names.

    Raises:
        TypeError: When ``value`` is not a supported topic representation.
        ValueError: When no non-empty topic names are provided.
    """
    if isinstance(value, (list, tuple)):
        topics = [normalize_non_empty_str(item, field='topic') for item in value]
        if not topics:
            raise ValueError('topics must be non-empty')
        return tuple(topics)
    if isinstance(value, str):
        parts = [item.strip() for item in value.split(',') if item.strip()]
        if not parts:
            raise ValueError('topics must be non-empty')
        return tuple(parts)
    raise TypeError('topics must be a list or comma-separated string')


def _parse_kafka_uri(uri: str) -> Tuple[str, Tuple[str, ...]]:
    """Parse a Kafka URI into bootstrap servers and topics.

    Args:
        uri (str): Kafka URI or raw bootstrap server string.

    Returns:
        Tuple[str, Tuple[str, ...]]: Bootstrap servers and parsed topics.
    """
    uri = normalize_non_empty_str(uri, field='source.uri')
    if '://' not in uri:
        return uri, ()
    from urllib.parse import parse_qs
    from urllib.parse import urlparse

    parsed = urlparse(uri)
    if parsed.scheme and parsed.scheme != 'kafka':
        return uri, ()
    bootstrap = parsed.netloc or parsed.path
    path = parsed.path.lstrip('/')
    topics: Tuple[str, ...] = ()
    if path:
        topics = _parse_topics(path.replace('/', ','))
    else:
        query = parse_qs(parsed.query or '')
        if 'topics' in query:
            topics = _parse_topics(','.join(query.get('topics') or []))
        elif 'topic' in query:
            topics = _parse_topics(','.join(query.get('topic') or []))
    return bootstrap, topics


def _decode_value(value: Any, *, value_format: str) -> Any:
    """Decode a Kafka message value.

    Args:
        value (Any): Raw message value.
        value_format (str): Payload format hint.

    Returns:
        Any: Decoded payload value.
    """
    if isinstance(value, bytes):
        value = value.decode('utf-8')
    if value_format in ('json', 'jsonl'):
        if isinstance(value, str):
            return json.loads(value)
        return value
    if value_format == 'text':
        return value if isinstance(value, str) else str(value)
    if value_format == 'auto':
        if isinstance(value, str):
            stripped = value.lstrip()
            if stripped.startswith(('{', '[')):
                try:
                    return json.loads(value)
                except (TypeError, ValueError):
                    return value
        return value
    return value


def _format_kafka_timestamp(timestamp_ms: Optional[object]) -> Optional[str]:
    """Format a Kafka timestamp in UTC.

    Args:
        timestamp_ms (Optional[object]): Kafka timestamp in milliseconds.

    Returns:
        Optional[str]: ISO-like UTC timestamp or ``None`` when unavailable.
    """
    if timestamp_ms is None:
        return None
    if not isinstance(timestamp_ms, (int, float)):
        return None
    formatted = datetime.fromtimestamp(
        float(timestamp_ms) / 1000.0,
        tz=timezone.utc,
    )
    return formatted.strftime('%Y-%m-%dT%H:%M:%S')


def _event_from_message(message: Any, *, value_format: str) -> Event:
    """Convert a Kafka message into an event mapping.

    Args:
        message (Any): Kafka message object or payload.
        value_format (str): Payload format hint.

    Returns:
        Event: Normalized event mapping.
    """
    payload = getattr(message, 'value', message)
    payload = _decode_value(payload, value_format=value_format)
    event = dict(payload) if isinstance(payload, Mapping) else {'payload': payload}

    key = getattr(message, 'key', None)
    if key is not None:
        event.setdefault('pk', key.decode('utf-8') if isinstance(key, bytes) else str(key))
    if 'op' not in event:
        event['op'] = 'c'

    timestamp = getattr(message, 'timestamp', None)
    source_ts = event.get('source_ts')
    if source_ts is None:
        formatted = _format_kafka_timestamp(timestamp)
        if formatted is not None:
            event['source_ts'] = formatted

    for attr, key_name in (
        ('topic', 'kafka.topic'),
        ('partition', 'kafka.partition'),
        ('offset', 'kafka.offset'),
        ('timestamp', 'kafka.timestamp_ms'),
        ('headers', 'kafka.headers'),
    ):
        value = getattr(message, attr, None)
        if value is not None:
            event[key_name] = value
    return event


def _collect_messages(consumer: Any, *, max_messages: int, timeout_s: float) -> List[Any]:
    """Collect up to ``max_messages`` from a consumer.

    Args:
        consumer (Any): Consumer object exposing ``poll`` or iteration.
        max_messages (int): Maximum number of messages to collect.
        timeout_s (float): Poll timeout in seconds.

    Returns:
        List[Any]: Collected Kafka messages.
    """
    messages: List[Any] = []
    poll = getattr(consumer, 'poll', None)
    if callable(poll):
        timeout_ms = int(timeout_s * 1000)
        records = poll(timeout_ms=timeout_ms, max_records=max_messages)
        if isinstance(records, Mapping):
            for batch in records.values():
                messages.extend(list(batch))
        return messages[:max_messages]

    for message in consumer:
        messages.append(message)
        if len(messages) >= max_messages:
            break
    return messages
