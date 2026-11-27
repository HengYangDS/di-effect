"""Pipeline builder for the hot path health example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from examples.data_platform.observability._hot_path_health.constants import CATALOG_OWNER
from examples.data_platform.observability._hot_path_health.constants import CATALOG_TIER
from examples.data_platform.observability._hot_path_health.constants import GOV_CLASSIFICATION
from examples.data_platform.observability._hot_path_health.constants import GOV_REGION
from examples.data_platform.observability._hot_path_health.constants import OWNERSHIP_TEAM
from examples.data_platform.observability._hot_path_health.constants import PIPELINE_NAME
from examples.data_platform.observability._hot_path_health.constants import RELEASE_VERSION
from examples.data_platform.observability._hot_path_health.constants import WORKLOAD_CLASS
from examples.data_platform.observability._hot_path_health.steps import ingest_tick_events
from examples.data_platform.observability._hot_path_health.steps import minute_base_v0
from examples.data_platform.observability._hot_path_health.steps import minute_patch
from examples.data_platform.observability._hot_path_health.steps import publish_minute_rt

# ============================================================================
# Public API
# ============================================================================


def build_hot_path_health_spec() -> PipelineSpec:
    """Build the hot path health pipeline spec."""
    return (
        pipeline(
            PIPELINE_NAME,
            metadata={
                "catalog.owner": CATALOG_OWNER,
                "catalog.tier": CATALOG_TIER,
                "ownership.team": OWNERSHIP_TEAM,
                "governance.classification": GOV_CLASSIFICATION,
                "governance.region": GOV_REGION,
                "workload.class": WORKLOAD_CLASS,
                "release.version": RELEASE_VERSION,
            },
        )
        .steps(ingest_tick_events, minute_base_v0, minute_patch, publish_minute_rt)
        .connect(ingest_tick_events, minute_base_v0)
        .connect(minute_base_v0, minute_patch)
        .connect(minute_base_v0, publish_minute_rt)
        .connect(minute_patch, publish_minute_rt)
        .build()
    )
