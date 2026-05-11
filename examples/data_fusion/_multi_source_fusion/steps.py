"""Pipeline steps for the multi-source fusion example."""

# ============================================================================
# Imports
# ============================================================================

from typing import List

from di_effect_data.cdc.multi_source import merge_latest_rows
from di_effect_data.pipeline.dsl.steps import step
from examples.data_fusion._multi_source_fusion.types import Row

# ============================================================================
# Public API
# ============================================================================


@step(name='merge_bars', inputs=('bars_rdbms', 'bars_csv'), outputs=('bars_fused',))
def merge_bars(rdbms_rows: List[Row], csv_rows: List[Row]) -> List[Row]:
    """Merge RDBMS and CSV bars with last-write-wins semantics."""
    return list(
        merge_latest_rows(
            rdbms_rows,
            csv_rows,
            key_field='bar_id',
            ts_field='updated_at',
        )
    )
