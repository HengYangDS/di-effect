"""Pipeline builder for the hot path health example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from examples.governance_and_quality._hotpath_monitoring.constants import CATALOG_OWNER
from examples.governance_and_quality._hotpath_monitoring.constants import CATALOG_TIER
from examples.governance_and_quality._hotpath_monitoring.constants import GOV_CLASSIFICATION
from examples.governance_and_quality._hotpath_monitoring.constants import GOV_REGION
from examples.governance_and_quality._hotpath_monitoring.constants import OWNERSHIP_TEAM
from examples.governance_and_quality._hotpath_monitoring.constants import PIPELINE_NAME
from examples.governance_and_quality._hotpath_monitoring.constants import RELEASE_VERSION
from examples.governance_and_quality._hotpath_monitoring.constants import WORKLOAD_CLASS
from examples.governance_and_quality._hotpath_monitoring.steps import ingest_tick_events
from examples.governance_and_quality._hotpath_monitoring.steps import minute_base_v0
from examples.governance_and_quality._hotpath_monitoring.steps import minute_patch
from examples.governance_and_quality._hotpath_monitoring.steps import publish_minute_rt

# ============================================================================
# Public API
# ============================================================================


def build_hot_path_health_spec() -> PipelineSpec:
    """Build the hot path health pipeline spec."""
    return (
        pipeline(
            PIPELINE_NAME,
            metadata={
                'catalog.owner': CATALOG_OWNER,
                'catalog.tier': CATALOG_TIER,
                'ownership.team': OWNERSHIP_TEAM,
                'governance.classification': GOV_CLASSIFICATION,
                'governance.region': GOV_REGION,
                'workload.class': WORKLOAD_CLASS,
                'release.version': RELEASE_VERSION,
            },
        )
        .steps(ingest_tick_events, minute_base_v0, minute_patch, publish_minute_rt)
        .connect(ingest_tick_events, minute_base_v0)
        .connect(minute_base_v0, minute_patch)
        .connect(minute_base_v0, publish_minute_rt)
        .connect(minute_patch, publish_minute_rt)
        .build()
    )
