"""Kafka adapter helpers for di-effect.

Responsibility: Adapt kafka adapter helpers for di-effect.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Iterable
from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import require_callable

# ============================================================================
# Dependency Guard
# ============================================================================

_KAFKA = optional('kafka-python', import_path='kafka')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'create_kafka_consumer',
    'create_kafka_producer',
]

# ============================================================================
# Public API
# ============================================================================


def create_kafka_consumer(
    topics: Iterable[str],
    *,
    module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a Kafka consumer using kafka-python.

    Args:
        topics (Iterable[str]): Topic names to subscribe to.
        module (Optional[object]): Optional kafka module override.
        **kwargs (Any): Extra keyword arguments forwarded to `KafkaConsumer`.

    Returns:
        Any: Kafka consumer instance.

    Raises:
        ValueError: If no topics are provided.
    """
    topics_list = [normalize_non_empty_str(topic, field='topic') for topic in topics]
    if not topics_list:
        raise ValueError('topics must be non-empty')
    driver = module or _KAFKA.require('kafka')
    consumer_class = getattr(driver, 'KafkaConsumer', None)
    consumer_class = require_callable(consumer_class, message='kafka KafkaConsumer not callable')
    return consumer_class(*topics_list, **kwargs)


def create_kafka_producer(
    *,
    module: Optional[object] = None,
    **kwargs: Any,
) -> Any:
    """Create a Kafka producer using kafka-python.

    Args:
        module (Optional[object]): Optional kafka module override.
        **kwargs (Any): Extra keyword arguments forwarded to `KafkaProducer`.

    Returns:
        Any: Kafka producer instance.
    """
    driver = module or _KAFKA.require('kafka')
    producer_class = getattr(driver, 'KafkaProducer', None)
    producer_class = require_callable(producer_class, message='kafka KafkaProducer not callable')
    return producer_class(**kwargs)
