"""Pipeline steps for the multi-sink example."""

# ============================================================================
# Imports
# ============================================================================

from typing import List

from di_effect_data.pipeline.dsl.steps import step
from examples.data_fusion._multi_sink.types import Row

# ============================================================================
# Public API
# ============================================================================


@step(name='transform_bars', inputs=('bars_raw',), outputs=('bars_features',))
def transform_bars(rows: List[Row]) -> List[Row]:
    """Transform raw bars into feature rows."""
    return [
        {
            'trade_date': row['trade_date'],
            'symbol': row['symbol'],
            'close': row['close'],
            'ret': round(float(row['close']) / float(row['open']) - 1.0, 6),
        }
        for row in rows
    ]
