"""Kafka adapter helpers for di-effect."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Iterable
from typing import Optional

from di_effect_core.normalize import normalize_non_empty_str
from di_effect_core.optional import optional

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'create_kafka_consumer',
    'create_kafka_producer',
]

# ============================================================================
# Types and Constants
# ============================================================================

_KAFKA = optional('kafka-python', import_path='kafka')

# ============================================================================
# Public API
# ============================================================================


def create_kafka_consumer(
    topics: Iterable[str],
    *,
    module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a Kafka consumer using kafka-python."""
    topics_list = [normalize_non_empty_str(topic, field='topic') for topic in topics]
    if not topics_list:
        raise ValueError('topics must be non-empty')
    driver = module or _KAFKA.require('kafka')
    consumer_class = getattr(driver, 'KafkaConsumer', None)
    if not callable(consumer_class):
        raise AttributeError('kafka KafkaConsumer not callable')  # noqa: TRY004
    return consumer_class(*topics_list, **kwargs)


def create_kafka_producer(
    *,
    module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a Kafka producer using kafka-python."""
    driver = module or _KAFKA.require('kafka')
    producer_class = getattr(driver, 'KafkaProducer', None)
    if not callable(producer_class):
        raise AttributeError('kafka KafkaProducer not callable')  # noqa: TRY004
    return producer_class(**kwargs)
