"""Kafka event adapters.

Responsibility: Publish normalized event envelopes through Kafka-compatible producers.
Usage: Import to publish events or wrap an existing Kafka producer.
Boundary: No Postgres persistence or event-store SQL behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Dict
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_adapters.integrations.dependencies import adapter_optional_dependency
from di_effect_adapters.integrations.dependencies import require_adapter_dependency
from di_effect_adapters.integrations.registry import DEPENDENCY_KAFKA
from di_effect_adapters.messaging.payload import serialize_event
from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_contracts.events import Event
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable

# ============================================================================
# Types and Constants
# ============================================================================

_KAFKA = adapter_optional_dependency(DEPENDENCY_KAFKA)

# ============================================================================
# Public API
# ============================================================================


def kafka_publish_event(
    event: Event,
    *,
    topic: str,
    producer: Optional[object] = None,
    kafka_module: Optional[object] = None,
    serializer: Optional[Callable[[Event], object]] = None,
    key: Optional[bytes] = None,
    headers: Optional[Sequence[Tuple[str, bytes]]] = None,
    **producer_kwargs: object,
) -> object:
    """Publish an event to Kafka using kafka-python."""
    normalized_topic = normalize_non_empty_str(topic, field='topic')
    active_producer = _resolve_kafka_producer(
        producer=producer,
        kafka_module=kafka_module,
        kwargs=producer_kwargs,
    )
    payload = serializer(event) if serializer is not None else serialize_event(event)
    if isinstance(payload, str):
        payload = payload.encode('utf-8')
    send = getattr(active_producer, 'send', None)
    send = require_callable(send, message='Kafka producer send method not found')
    return send(normalized_topic, value=payload, key=key, headers=headers)


@frozen
class KafkaEventPublisher:
    """Kafka event publisher wrapper."""

    _producer: object
    _topic: str = field(converter=lambda topic: normalize_non_empty_str(topic, field='topic'))

    def publish(self, event: Event) -> object:
        """Publish an event to Kafka."""
        return kafka_publish_event(event, topic=self._topic, producer=self._producer)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_kafka_producer(
    *,
    producer: Optional[object],
    kafka_module: Optional[object],
    kwargs: Dict[str, object],
) -> object:
    """Resolve a Kafka producer instance."""
    if producer is not None:
        return producer
    module = require_adapter_dependency(
        DEPENDENCY_KAFKA,
        feature='kafka',
        label='kafka',
        module=kafka_module,
    )
    factory = getattr(module, 'KafkaProducer', None)
    factory = require_callable(factory, message='KafkaProducer not found')
    return factory(**dict(kwargs))
