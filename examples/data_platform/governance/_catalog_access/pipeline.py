"""Pipeline builder for the catalog governance example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.spec.core import PipelineSpec
from examples.data_platform._runtime._run_context import build_run_context
from examples.data_platform.governance._catalog_access.constants import ACCESS_ACTOR
from examples.data_platform.governance._catalog_access.constants import ACCESS_ENV
from examples.data_platform.governance._catalog_access.constants import ACCESS_ROLE
from examples.data_platform.governance._catalog_access.constants import BI_METRICS
from examples.data_platform.governance._catalog_access.constants import BI_MODEL
from examples.data_platform.governance._catalog_access.constants import BI_WORKSPACE
from examples.data_platform.governance._catalog_access.constants import CATALOG_NAME
from examples.data_platform.governance._catalog_access.constants import CATALOG_OWNER
from examples.data_platform.governance._catalog_access.constants import CATALOG_TIER
from examples.data_platform.governance._catalog_access.constants import DEFAULT_TRADE_DATE
from examples.data_platform.governance._catalog_access.constants import FRESHNESS_SLA_S
from examples.data_platform.governance._catalog_access.constants import GOV_CLASSIFICATION
from examples.data_platform.governance._catalog_access.constants import GOV_REGION
from examples.data_platform.governance._catalog_access.constants import LINEAGE_EMIT
from examples.data_platform.governance._catalog_access.constants import MART_DATASET
from examples.data_platform.governance._catalog_access.constants import OWNERSHIP_CONTACT
from examples.data_platform.governance._catalog_access.constants import OWNERSHIP_TEAM
from examples.data_platform.governance._catalog_access.constants import PIPELINE_NAME
from examples.data_platform.governance._catalog_access.constants import QUALITY_PROFILE
from examples.data_platform.governance._catalog_access.constants import RELEASE_VERSION
from examples.data_platform.governance._catalog_access.constants import SLA_MAX_DURATION_S
from examples.data_platform.governance._catalog_access.constants import WORKLOAD_CLASS
from examples.data_platform.governance._catalog_access.steps import curate_daily_bars
from examples.data_platform.governance._catalog_access.steps import publish_factor_mart

# ============================================================================
# Public API
# ============================================================================


def build_catalog_governance_spec() -> PipelineSpec:
    """Build the catalog governance pipeline spec."""
    run_context = build_run_context(trade_date=DEFAULT_TRADE_DATE)
    return (
        pipeline(
            PIPELINE_NAME,
            metadata={
                'catalog.name': CATALOG_NAME,
                'catalog.owner': CATALOG_OWNER,
                'catalog.tier': CATALOG_TIER,
                'dataset.id': MART_DATASET,
                'bi.model': BI_MODEL,
                'bi.metrics': list(BI_METRICS),
                'bi.workspace': BI_WORKSPACE,
                'governance.classification': GOV_CLASSIFICATION,
                'governance.region': GOV_REGION,
                'quality.profile': QUALITY_PROFILE,
                'ownership.team': OWNERSHIP_TEAM,
                'ownership.contact': OWNERSHIP_CONTACT,
                'workload.class': WORKLOAD_CLASS,
                'sla.max_duration_s': SLA_MAX_DURATION_S,
                'obs.freshness_sla_s': FRESHNESS_SLA_S,
                'release.version': RELEASE_VERSION,
                'lineage.emit': LINEAGE_EMIT,
                'access.role': ACCESS_ROLE,
                'access.actor': ACCESS_ACTOR,
                'access.env': ACCESS_ENV,
                'pipeline.ir.hash': 'dummy-hash-governance',
            },
            run_context=run_context,
            require_run_context=True,
        )
        .steps(curate_daily_bars, publish_factor_mart)
        .build()
    )
