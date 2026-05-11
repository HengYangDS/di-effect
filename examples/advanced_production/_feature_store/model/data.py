"""Data builders for the stage 5 feature store example."""

# ============================================================================
# Imports
# ============================================================================

from typing import List

from examples.advanced_production._feature_store.model.types import TrainingRow

# ============================================================================
# Public API
# ============================================================================


def sample_training_rows() -> List[TrainingRow]:
    """Sample training rows."""
    return [
        {
            'trade_date': '2026-01-02',
            'symbol': '600000.SH',
            'open': 10.0,
            'close': 10.5,
            'volume': 1000.0,
            'next_ret': 0.012,
        },
        {
            'trade_date': '2026-01-02',
            'symbol': '000001.SZ',
            'open': 12.0,
            'close': 12.6,
            'volume': 800.0,
            'next_ret': -0.004,
        },
        {
            'trade_date': '2026-01-02',
            'symbol': '000002.SZ',
            'open': 8.8,
            'close': 9.1,
            'volume': 600.0,
            'next_ret': 0.006,
        },
    ]
