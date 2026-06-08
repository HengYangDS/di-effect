"""Pipeline builder for the feature-store reference example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from examples.data_platform._runtime._run_context import build_run_context
from examples.data_platform.feature_store._model.constants import CATALOG_NAME
from examples.data_platform.feature_store._model.constants import CATALOG_OWNER
from examples.data_platform.feature_store._model.constants import CATALOG_TIER
from examples.data_platform.feature_store._model.constants import DATASET_ID
from examples.data_platform.feature_store._model.constants import DEFAULT_TRADE_DATE
from examples.data_platform.feature_store._model.constants import FRESHNESS_SLA_S
from examples.data_platform.feature_store._model.constants import LINEAGE_EMIT
from examples.data_platform.feature_store._model.constants import OWNERSHIP_TEAM
from examples.data_platform.feature_store._model.constants import PIPELINE_NAME
from examples.data_platform.feature_store._model.constants import QUALITY_PROFILE
from examples.data_platform.feature_store._model.constants import RELEASE_VERSION
from examples.data_platform.feature_store._workflow.steps import build_factor_features
from examples.data_platform.feature_store._workflow.steps import build_training_dataset
from examples.data_platform.feature_store._workflow.steps import build_training_snapshot
from examples.data_platform.feature_store._workflow.steps import publish_online_features

# ============================================================================
# Public API
# ============================================================================


def build_feature_store_spec() -> PipelineSpec:
    """Build the feature-store reference pipeline spec."""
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
