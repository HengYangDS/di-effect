"""Pipeline steps for the pipeline monitoring example."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_data.pipeline.dsl.steps import step

# ============================================================================
# Public API
# ============================================================================


@step(
    name='normalize_daily_bars',
    inputs=('ds://raw/a_share/daily_bars',),
    outputs=('ds://curated/a_share/daily_bars',),
)
def normalize_daily_bars(rows: list[Mapping[str, object]]) -> list[Mapping[str, object]]:
    """Normalize A-share daily bars for the curated dataset."""
    return rows
