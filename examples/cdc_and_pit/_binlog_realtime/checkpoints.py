"""Checkpoint helpers for the binlog CDC PIT example."""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from typing import Dict
from typing import Mapping
from typing import Tuple

# ============================================================================
# Private Helpers
# ============================================================================


def _parse_ts(value: str) -> datetime:
    """Parse ts."""
    return datetime.strptime(value, '%Y-%m-%dT%H:%M:%S').replace(tzinfo=timezone.utc)


def _checkpoint_key(checkpoint: Mapping[str, object]) -> Tuple[datetime, int]:
    """Build checkpoint key."""
    if not checkpoint:
        return (datetime.min.replace(tzinfo=timezone.utc), 0)
    ts = _parse_ts(str(checkpoint.get('last_source_ts')))
    seq = int(checkpoint.get('last_source_seq', 0))
    return ts, seq


def _checkpoint_consistency(
    *,
    stream_checkpoint: Mapping[str, object],
    bars_checkpoint: Mapping[str, object],
    fundamentals_checkpoint: Mapping[str, object],
) -> Dict[str, object]:
    """Build checkpoint consistency."""
    stream_key = _checkpoint_key(stream_checkpoint)
    bars_key = _checkpoint_key(bars_checkpoint)
    fundamentals_key = _checkpoint_key(fundamentals_checkpoint)
    max_table = max(bars_key, fundamentals_key)
    return {
        'stream_ge_bars': stream_key >= bars_key,
        'stream_ge_fundamentals': stream_key >= fundamentals_key,
        'stream_eq_max_table': stream_key == max_table,
    }
