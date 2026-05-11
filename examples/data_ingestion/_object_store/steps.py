"""Pipeline steps for the object store example."""

# ============================================================================
# Imports
# ============================================================================

import csv
from io import StringIO
from typing import List

from di_effect_data.pipeline.dsl.steps import step
from examples.data_ingestion._object_store.types import Row

# ============================================================================
# Public API
# ============================================================================


@step(name='parse_bars', inputs=('bars_raw',), outputs=('bars_rows',))
def parse_bars(raw: object) -> List[Row]:
    """Parse bars from CSV bytes or list payload."""
    if isinstance(raw, list):
        return [
            {
                'trade_date': str(row['trade_date']),
                'symbol': str(row['symbol']),
                'close': float(row['close']),
            }
            for row in raw
        ]
    if not isinstance(raw, (bytes, bytearray, memoryview)):
        raise TypeError('bars_raw must be bytes or list')
    text = bytes(raw).decode('utf-8')
    reader = csv.DictReader(StringIO(text))
    rows = []
    for row in reader:
        rows.append(
            {
                'trade_date': str(row['trade_date']),
                'symbol': str(row['symbol']),
                'close': float(row['close']),
            }
        )
    return rows
