"""Data builders for the quality lineage example."""

# ============================================================================
# Imports
# ============================================================================

from examples.data_platform.governance._quality_lineage.types import Row

# ============================================================================
# Public API
# ============================================================================


def sample_rows() -> list[Row]:
    """Sample rows."""
    return [
        {
            'trade_date': '2026-01-02',
            'symbol': '600000.SH',
            'open': 10.0,
            'close': 10.2,
            'volume': 1000,
        },
        {
            'trade_date': '2026-01-02',
            'symbol': '000001.SZ',
            'open': 8.8,
            'close': 9.1,
            'volume': 1200,
        },
    ]
