"""Kafka source runtime helpers.

Responsibility: Build Kafka consumers from metadata and collect one micro-batch of events.
Usage: Import from connector registration and focused tests.
Boundary: Source runtime only; registration and step builders live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from typing import List
from typing import Optional

from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_data.io.streaming.kafka.config import _Metadata
from di_effect_data.io.streaming.kafka.config import parse_kafka_source_config
from di_effect_data.io.streaming.kafka.consumer import create_kafka_consumer
from di_effect_data.io.streaming.kafka.events import _EventList
from di_effect_data.io.streaming.kafka.events import build_kafka_events

# ============================================================================
# Public API
# ============================================================================


def read_kafka_source(
    metadata: _Metadata,
    *,
    module: Optional[object] = None,
) -> _EventList:
    """Read Kafka events using source metadata."""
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


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_messages(consumer: object, *, max_messages: int, timeout_s: float) -> List[object]:
    messages: List[object] = []
    poll = getattr(consumer, 'poll', None)
    if callable(poll):
        timeout_ms = int(timeout_s * 1000)
        records = poll(timeout_ms=timeout_ms, max_records=max_messages)
        if isinstance(records, Mapping):
            for batch in records.values():
                messages.extend(list(batch))
        return messages[:max_messages]

    if not isinstance(consumer, Iterable):
        raise TypeError('kafka consumer must be iterable when poll() is unavailable')
    for message in consumer:
        messages.append(message)
        if len(messages) >= max_messages:
            break
    return messages
