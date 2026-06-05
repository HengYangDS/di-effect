"""Pipeline builder for the stage 1 monitoring example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from examples.data_platform._runtime._run_context import build_run_context
from examples.data_platform.observability._pipeline_monitoring.constants import CATALOG_OWNER
from examples.data_platform.observability._pipeline_monitoring.constants import CATALOG_TIER
from examples.data_platform.observability._pipeline_monitoring.constants import DATASET_ID
from examples.data_platform.observability._pipeline_monitoring.constants import DEFAULT_TRADE_DATE
from examples.data_platform.observability._pipeline_monitoring.constants import PIPELINE_NAME
from examples.data_platform.observability._pipeline_monitoring.constants import RELEASE_VERSION
from examples.data_platform.observability._pipeline_monitoring.steps import normalize_daily_bars

# ============================================================================
# Public API
# ============================================================================


def build_stage1_monitoring_spec() -> PipelineSpec:
    """Build the stage 1 monitoring pipeline spec."""
    run_context = build_run_context(trade_date=DEFAULT_TRADE_DATE)
    return (
        pipeline(
            PIPELINE_NAME,
            metadata={
                'catalog.owner': CATALOG_OWNER,
                'catalog.tier': CATALOG_TIER,
                'dataset.id': DATASET_ID,
                'release.version': RELEASE_VERSION,
                'pipeline.ir.hash': 'dummy-hash-monitoring',
            },
            run_context=run_context,
            require_run_context=True,
        )
        .steps(normalize_daily_bars)
        .build()
    )
