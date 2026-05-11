"""Pipeline builder for the stage 5 feature store example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from examples.advanced_production._feature_store.model.constants import CATALOG_NAME
from examples.advanced_production._feature_store.model.constants import CATALOG_OWNER
from examples.advanced_production._feature_store.model.constants import CATALOG_TIER
from examples.advanced_production._feature_store.model.constants import DATASET_ID
from examples.advanced_production._feature_store.model.constants import DEFAULT_TRADE_DATE
from examples.advanced_production._feature_store.model.constants import FRESHNESS_SLA_S
from examples.advanced_production._feature_store.model.constants import LINEAGE_EMIT
from examples.advanced_production._feature_store.model.constants import OWNERSHIP_TEAM
from examples.advanced_production._feature_store.model.constants import PIPELINE_NAME
from examples.advanced_production._feature_store.model.constants import QUALITY_PROFILE
from examples.advanced_production._feature_store.model.constants import RELEASE_VERSION
from examples.advanced_production._feature_store.workflow.steps import build_factor_features
from examples.advanced_production._feature_store.workflow.steps import build_training_dataset
from examples.advanced_production._feature_store.workflow.steps import build_training_snapshot
from examples.advanced_production._feature_store.workflow.steps import publish_online_features
from examples.solutions.data_platform._shared._run_context import build_run_context

# ============================================================================
# Public API
# ============================================================================


def build_stage5_feature_store_spec() -> PipelineSpec:
    """Build the stage 5 feature store pipeline spec."""
    run_context = build_run_context(trade_date=DEFAULT_TRADE_DATE)
    return (
        pipeline(
            PIPELINE_NAME,
            metadata={
                'catalog.name': CATALOG_NAME,
                'catalog.owner': CATALOG_OWNER,
                'catalog.tier': CATALOG_TIER,
                'dataset.id': DATASET_ID,
                'quality.profile': QUALITY_PROFILE,
                'ownership.team': OWNERSHIP_TEAM,
                'obs.freshness_sla_s': FRESHNESS_SLA_S,
                'lineage.emit': LINEAGE_EMIT,
                'release.version': RELEASE_VERSION,
                'pipeline.ir.hash': 'dummy-hash-feature-store',
            },
            run_context=run_context,
            require_run_context=True,
        )
        .steps(
            build_training_snapshot,
            build_factor_features,
            publish_online_features,
            build_training_dataset,
        )
        .build()
    )
