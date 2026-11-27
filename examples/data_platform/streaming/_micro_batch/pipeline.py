"""Pipeline builder for the micro-batch streaming example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from examples.data_platform._runtime._run_context import build_run_context
from examples.data_platform.streaming._micro_batch.constants import DATASET_ID
from examples.data_platform.streaming._micro_batch.constants import DEFAULT_TRADE_DATE
from examples.data_platform.streaming._micro_batch.constants import FREQUENCY
from examples.data_platform.streaming._micro_batch.constants import FRESHNESS_SLA_S
from examples.data_platform.streaming._micro_batch.constants import MODE
from examples.data_platform.streaming._micro_batch.constants import PIPELINE_NAME
from examples.data_platform.streaming._micro_batch.constants import RELEASE_VERSION
from examples.data_platform.streaming._micro_batch.constants import TRIGGER_EVENT
from examples.data_platform.streaming._micro_batch.constants import TRIGGER_SOURCE
from examples.data_platform.streaming._micro_batch.constants import TRIGGER_TYPE
from examples.data_platform.streaming._micro_batch.steps import apply_stream_events

# ============================================================================
# Public API
# ============================================================================


def build_micro_batch_streaming_spec() -> PipelineSpec:
    """Build the micro-batch streaming pipeline spec."""
    run_context = build_run_context(
        trade_date=DEFAULT_TRADE_DATE,
        frequency=FREQUENCY,
        mode=MODE,
    )
    return (
        pipeline(
            PIPELINE_NAME,
            metadata={
                "trigger.type": TRIGGER_TYPE,
                "trigger.source": TRIGGER_SOURCE,
                "trigger.event": TRIGGER_EVENT,
                "obs.freshness_sla_s": FRESHNESS_SLA_S,
                "dataset.id": DATASET_ID,
                "release.version": RELEASE_VERSION,
                "pipeline.ir.hash": "dummy-hash-streaming",
            },
            run_context=run_context,
            require_run_context=True,
        )
        .steps(apply_stream_events)
        .build()
    )
