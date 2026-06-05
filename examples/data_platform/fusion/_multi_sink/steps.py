"""Pipeline steps for the multi-sink example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.pipeline.dsl.steps import step
from examples.data_platform.fusion._multi_sink.types import Row

# ============================================================================
# Public API
# ============================================================================


@step(name='transform_bars', inputs=('bars_raw',), outputs=('bars_features',))
def transform_bars(rows: list[Row]) -> list[Row]:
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
