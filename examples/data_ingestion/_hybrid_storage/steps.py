"""Pipeline steps for the hybrid storage example."""

# ============================================================================
# Imports
# ============================================================================

import csv
from io import StringIO
from typing import List

from di_effect_data.pipeline.dsl.steps import step
from examples.data_ingestion._hybrid_storage.types import Row

# ============================================================================
# Public API
# ============================================================================


@step(inputs=('fundamentals_raw',), outputs=('fundamentals_rows',))
def parse_fundamentals(raw: object) -> List[Row]:
    """Parse fundamentals from CSV bytes or list payload."""
    if isinstance(raw, list):
        return [
            {
                'symbol': str(row['symbol']),
                'report_end': str(row['report_end']),
                'net_income': float(row['net_income']),
            }
            for row in raw
        ]
    if not isinstance(raw, (bytes, bytearray, memoryview)):
        raise TypeError('fundamentals_raw must be bytes or list')
    reader = csv.DictReader(StringIO(bytes(raw).decode('utf-8')))
    return [
        {
            'symbol': str(row['symbol']),
            'report_end': str(row['report_end']),
            'net_income': float(row['net_income']),
        }
        for row in reader
    ]


@step(
    name='transform_fundamentals', inputs=('fundamentals_rows',), outputs=('fundamentals_curated',)
)
def transform_fundamentals(rows: List[Row]) -> List[Row]:
    """Transform fundamentals into curated metrics."""
    return [
        {
            'symbol': row['symbol'],
            'report_end': row['report_end'],
            'net_income': row['net_income'],
            'net_income_k': round(row['net_income'] / 1000.0, 3),
        }
        for row in rows
    ]


@step(name='prepare_export', inputs=('fundamentals_curated',), outputs=('fundamentals_export',))
def prepare_export(rows: List[Row]) -> List[Row]:
    """Prepare curated fundamentals for export."""
    return [
        {
            'symbol': row['symbol'],
            'report_end': row['report_end'],
            'net_income': row['net_income'],
            'net_income_k': row['net_income_k'],
        }
        for row in rows
    ]
