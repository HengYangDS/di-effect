"""Pipeline steps for the stage 3 streaming example."""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Mapping

from di_effect_data.cdc.state.zipper import merge_cdc_events
from di_effect_data.pipeline.dsl.steps import step
from examples.advanced_production._streaming.constants import CHECKPOINT_KEY
from examples.advanced_production._streaming.constants import CHECKPOINT_STORE_TYPE
from examples.advanced_production._streaming.constants import CHECKPOINT_STORE_URI
from examples.advanced_production._streaming.constants import KAFKA_BOOTSTRAP
from examples.advanced_production._streaming.constants import KAFKA_MAX_MESSAGES
from examples.advanced_production._streaming.constants import KAFKA_TIMEOUT_S
from examples.advanced_production._streaming.constants import KAFKA_TOPICS
from examples.advanced_production._streaming.constants import KAFKA_VALUE_FORMAT
from examples.advanced_production._streaming.constants import TRIGGER_SOURCE
from examples.advanced_production._streaming.types import Event

# ============================================================================
# Public API
# ============================================================================


@step(
    name='apply_stream_events',
    inputs=('ds://stream/a_share/ticks',),
    outputs=('ds://pit/a_share/ticks_zipper',),
    metadata={
        'source.type': TRIGGER_SOURCE,
        'source.params': {
            'bootstrap_servers': KAFKA_BOOTSTRAP,
            'topics': KAFKA_TOPICS,
            'max_messages': KAFKA_MAX_MESSAGES,
            'timeout_s': KAFKA_TIMEOUT_S,
            'value.format': KAFKA_VALUE_FORMAT,
        },
        'checkpoint.store.type': CHECKPOINT_STORE_TYPE,
        'checkpoint.store.uri': CHECKPOINT_STORE_URI,
        'checkpoint.key': CHECKPOINT_KEY,
    },
)
def apply_stream_events(events: List[Event]) -> List[Mapping[str, object]]:
    """Apply CDC events to the PIT zipper table.

    Inputs:
        events (List[Event]): CDC events to merge.

    Result:
        List[Mapping[str, object]]: Zippered records after applying events.
    """
    return merge_cdc_events(events)
