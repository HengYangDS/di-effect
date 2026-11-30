"""Kafka clients and event adapters.

Responsibility: Create Kafka consumers and producers, and publish normalized event envelopes.
Usage: Import to build a Kafka client, publish events or wrap an existing Kafka producer.
Boundary: No Postgres persistence or event-store SQL behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Iterable
from collections.abc import Sequence

from attrs import field
from attrs import frozen

from di_effect_adapters.integrations.dependencies import require_adapter_dependency
from di_effect_adapters.integrations.registry import DEPENDENCY_KAFKA
from di_effect_adapters.messaging.events import Event
from di_effect_adapters.messaging.payload import serialize_event
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable

# ============================================================================
# Public API
# ============================================================================


def create_kafka_consumer(
    topics: Iterable[str],
    *,
    module: object | None = None,
    **kwargs: object,
) -> object:
    """Create a Kafka consumer for the given topics using kafka-python."""
    topics_list = [normalize_non_empty_str(topic, field="topic") for topic in topics]
    if not topics_list:
        raise ValueError("topics must be non-empty")
    consumer_class = getattr(_kafka_driver(module), "KafkaConsumer", None)
    consumer_class = require_callable(consumer_class, message="kafka KafkaConsumer not callable")
    return consumer_class(*topics_list, **kwargs)


def create_kafka_producer(
    *,
    module: object | None = None,
    **kwargs: object,
) -> object:
    """Create a Kafka producer using kafka-python."""
    producer_class = getattr(_kafka_driver(module), "KafkaProducer", None)
    producer_class = require_callable(producer_class, message="kafka KafkaProducer not callable")
    return producer_class(**kwargs)


def kafka_publish_event(
    event: Event,
    *,
    topic: str,
    producer: object | None = None,
    kafka_module: object | None = None,
    serializer: Callable[[Event], object] | None = None,
    key: bytes | None = None,
    headers: Sequence[tuple[str, bytes]] | None = None,
    **producer_kwargs: object,
) -> object:
    """Publish an event to Kafka using kafka-python."""
    normalized_topic = normalize_non_empty_str(topic, field="topic")
    active_producer = (
        producer
        if producer is not None
        else create_kafka_producer(module=kafka_module, **producer_kwargs)
    )
    payload = serializer(event) if serializer is not None else serialize_event(event)
    if isinstance(payload, str):
        payload = payload.encode("utf-8")
    send = getattr(active_producer, "send", None)
    send = require_callable(send, message="Kafka producer send method not found")
    return send(normalized_topic, value=payload, key=key, headers=headers)


@frozen
class KafkaEventPublisher:
    """Kafka event publisher wrapper."""

    _producer: object
    _topic: str = field(converter=lambda topic: normalize_non_empty_str(topic, field="topic"))

    def publish(self, event: Event) -> object:
        """Publish an event to Kafka."""
        return kafka_publish_event(event, topic=self._topic, producer=self._producer)


# ============================================================================
# Private Helpers
# ============================================================================


def _kafka_driver(module: object | None) -> object:
    """Return the given kafka-python module, or the installed one."""
    return require_adapter_dependency(
        DEPENDENCY_KAFKA, feature="kafka", label="kafka", module=module
    )
