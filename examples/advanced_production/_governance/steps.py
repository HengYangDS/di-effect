"""Pipeline steps for the stage 2 governance example."""

# ============================================================================
# Imports
# ============================================================================

from typing import List

from di_effect_data.pipeline.dsl.steps import step
from examples.advanced_production._governance.constants import CURATED_DATASET
from examples.advanced_production._governance.constants import MART_DATASET
from examples.advanced_production._governance.constants import RAW_DATASET
from examples.advanced_production._governance.constants import SCHEMA_DAILY_BARS
from examples.advanced_production._governance.constants import SCHEMA_DAILY_VERSION
from examples.advanced_production._governance.constants import SCHEMA_FACTOR_MART
from examples.advanced_production._governance.constants import SCHEMA_MART_VERSION
from examples.advanced_production._governance.types import Row

# ============================================================================
# Public API
# ============================================================================


@step(
    name='curate_daily_bars',
    inputs=(RAW_DATASET,),
    outputs=(CURATED_DATASET,),
    metadata={'schema.name': SCHEMA_DAILY_BARS, 'schema.version': SCHEMA_DAILY_VERSION},
)
def curate_daily_bars(rows: List[Row]) -> List[Row]:
    """Curate daily bars for governance metadata."""
    return rows


@step(
    name='publish_factor_mart',
    inputs=(CURATED_DATASET,),
    outputs=(MART_DATASET,),
    metadata={'schema.name': SCHEMA_FACTOR_MART, 'schema.version': SCHEMA_MART_VERSION},
)
def publish_factor_mart(rows: List[Row]) -> List[Row]:
    """Publish the factor mart dataset."""
    return rows
