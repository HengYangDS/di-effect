"""Pipeline steps for the stage 1 monitoring example."""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Mapping

from di_effect_data.pipeline.dsl.steps import step

# ============================================================================
# Public API
# ============================================================================


@step(
    name='normalize_daily_bars',
    inputs=('ds://raw/a_share/daily_bars',),
    outputs=('ds://curated/a_share/daily_bars',),
)
def normalize_daily_bars(rows: List[Mapping[str, object]]) -> List[Mapping[str, object]]:
    """Normalize A-share daily bars for the curated dataset."""
    return rows
