"""Pipeline builder for the stage 3 streaming example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from examples.advanced_production._streaming.constants import DATASET_ID
from examples.advanced_production._streaming.constants import DEFAULT_TRADE_DATE
from examples.advanced_production._streaming.constants import FREQUENCY
from examples.advanced_production._streaming.constants import FRESHNESS_SLA_S
from examples.advanced_production._streaming.constants import MODE
from examples.advanced_production._streaming.constants import PIPELINE_NAME
from examples.advanced_production._streaming.constants import RELEASE_VERSION
from examples.advanced_production._streaming.constants import TRIGGER_EVENT
from examples.advanced_production._streaming.constants import TRIGGER_SOURCE
from examples.advanced_production._streaming.constants import TRIGGER_TYPE
from examples.advanced_production._streaming.steps import apply_stream_events
from examples.solutions.data_platform._shared._run_context import build_run_context

# ============================================================================
# Public API
# ============================================================================


def build_stage3_streaming_spec() -> PipelineSpec:
    """Build the stage 3 streaming pipeline spec."""
    run_context = build_run_context(
        trade_date=DEFAULT_TRADE_DATE,
        frequency=FREQUENCY,
        mode=MODE,
    )
    return (
        pipeline(
            PIPELINE_NAME,
            metadata={
                'trigger.type': TRIGGER_TYPE,
                'trigger.source': TRIGGER_SOURCE,
                'trigger.event': TRIGGER_EVENT,
                'obs.freshness_sla_s': FRESHNESS_SLA_S,
                'dataset.id': DATASET_ID,
                'release.version': RELEASE_VERSION,
                'pipeline.ir.hash': 'dummy-hash-streaming',
            },
            run_context=run_context,
            require_run_context=True,
        )
        .steps(apply_stream_events)
        .build()
    )
