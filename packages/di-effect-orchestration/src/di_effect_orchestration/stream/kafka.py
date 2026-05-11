"""Kafka adapter helpers for di-effect.

Responsibility: Adapt kafka adapter helpers for di-effect.
Usage: Use to bridge external systems into di-effect.
Boundary: No orchestration or lifecycle management beyond the adapter surface.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable
from di_effect_orchestration.runtime.integrations.dependencies import require_integration_dependency
from di_effect_orchestration.runtime.integrations.registry import INTEGRATION_KAFKA

# ============================================================================
# Public API
# ============================================================================


def create_kafka_consumer(
    topics: Iterable[str],
    *,
    module: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Create a Kafka consumer using kafka-python."""
    topics_list = [normalize_non_empty_str(topic, field='topic') for topic in topics]
    if not topics_list:
        raise ValueError('topics must be non-empty')
    driver = require_integration_dependency(
        INTEGRATION_KAFKA,
        feature='kafka',
        label='kafka',
        module=module,
    )
    consumer_class = getattr(driver, 'KafkaConsumer', None)
    consumer_class = require_callable(consumer_class, message='kafka KafkaConsumer not callable')
    return consumer_class(*topics_list, **kwargs)


def create_kafka_producer(
    *,
    module: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Create a Kafka producer using kafka-python."""
    driver = require_integration_dependency(
        INTEGRATION_KAFKA,
        feature='kafka',
        label='kafka',
        module=module,
    )
    producer_class = getattr(driver, 'KafkaProducer', None)
    producer_class = require_callable(producer_class, message='kafka KafkaProducer not callable')
    return producer_class(**kwargs)
