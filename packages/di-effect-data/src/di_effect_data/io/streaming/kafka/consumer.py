"""Kafka consumer construction helpers.

Responsibility: Create Kafka consumer instances from normalized topic inputs.
Usage: Import from streaming source readers and focused tests.
Boundary: Consumer construction only; source metadata parsing lives in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from typing import Optional

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.core import require_callable
from di_effect_data.io.connectors.semantics import CONNECTOR_KAFKA
from di_effect_data.runtime.integrations.dependencies import data_runtime_optional_dependency
from di_effect_data.runtime.integrations.registry import DEPENDENCY_KAFKA

# ============================================================================
# Types and Constants
# ============================================================================

_KAFKA = data_runtime_optional_dependency(DEPENDENCY_KAFKA)

# ============================================================================
# Public API
# ============================================================================


def create_kafka_consumer(
    topics: Iterable[str],
    *,
    module: Optional[object] = None,
    **kwargs: object,
) -> object:
    """Create a Kafka consumer for the given topics."""
    topics_list = [normalize_non_empty_str(topic, field='topic') for topic in topics]
    if not topics_list:
        raise ValueError('topics must be non-empty')
    driver = module or _KAFKA.require(CONNECTOR_KAFKA)
    consumer_class = getattr(driver, 'KafkaConsumer', None)
    consumer_class = require_callable(consumer_class, message='kafka KafkaConsumer not found')
    return consumer_class(*topics_list, **kwargs)
