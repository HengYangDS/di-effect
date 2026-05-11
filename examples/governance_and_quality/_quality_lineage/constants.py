"""Constants for the quality lineage example."""

# ============================================================================
# Types and Constants
# ============================================================================

CHECKPOINT_PATH = 'snapshot_checkpoint.json'
DEFAULT_TRADE_DATE = '2026-01-02'
SNAPSHOT_TIME = '2026-01-02T09:30:00'
ARTIFACTS_DIRNAME = 'data_map_quality_lineage'
QUALITY_CHECKS = (
    'row_count',
    'schema',
)
QUALITY_PARAMS = {
    'row_count': {'min_rows': 1},
    'schema': {
        'expected': ['trade_date', 'symbol', 'open', 'close', 'volume'],
        'allow_extra': False,
    },
}
GE_EXPECTATIONS = [
    {
        'expectation_type': 'expect_column_values_to_not_be_null',
        'kwargs': {'column': 'symbol'},
    },
    {
        'expectation_type': 'expect_column_values_to_be_between',
        'kwargs': {'column': 'close', 'min_value': 0},
    },
]
SODA_CHECKS = [
    'checks for dataset:',
    '  - row_count > 0',
    '  - missing_count(symbol) = 0',
    '  - min(close) > 0',
]
