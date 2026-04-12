"""CDC metrics helpers.

Responsibility: Compute lag and volume metrics from CDC event streams.
Usage: Use to derive monitoring payloads from CDC events.
Boundary: Does not emit metrics or store checkpoints.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping

from di_effect_core.normalize.numbers import normalize_int
from di_effect_data.cdc._shared import _require_source_ts
from di_effect_data.cdc.events import normalize_cdc_events
from di_effect_data.cdc.events import parse_ts

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'compute_cdc_metrics',
]

# ============================================================================
# Public API
# ============================================================================


def compute_cdc_metrics(events: Iterable[Mapping[str, object]]) -> Dict[str, object]:
    """Compute CDC lag and volume metrics.

    Args:
        events (Iterable[Mapping[str, object]]): CDC event mappings to summarize.

    Returns:
        Dict[str, object]: Metrics payload derived from the events.
    """
    normalized = normalize_cdc_events(events)
    if not normalized:
        return {}
    op_counts: Dict[str, int] = {'c': 0, 'u': 0, 'd': 0}
    binlog_counts: Dict[str, int] = {}
    table_counts: Dict[str, int] = {}
    lags: List[int] = []
    seq_values: List[int] = []
    log_positions: List[int] = []
    for event in normalized:
        op = str(event.get('op'))
        op_counts[op] = op_counts.get(op, 0) + 1
        table = event.get('table')
        if table:
            key = str(table)
            table_counts[key] = table_counts.get(key, 0) + 1
        binlog_file = event.get('binlog_file')
        if binlog_file:
            key = str(binlog_file)
            binlog_counts[key] = binlog_counts.get(key, 0) + 1
        source_ts = _require_source_ts(event)
        ingest_ts = str(event.get('ingest_ts') or source_ts)
        lags.append(int((parse_ts(ingest_ts) - parse_ts(source_ts)).total_seconds()))
        seq_values.append(normalize_int(event.get('source_seq', 0)))
        log_pos = event.get('log_pos')
        if isinstance(log_pos, int):
            log_positions.append(log_pos)
    lags_sorted = sorted(lags)
    seq_sorted = sorted(seq_values)
    metrics = {
        'events_total': len(normalized),
        'ops': op_counts,
        'tables': table_counts,
        'lag_seconds': {
            'min': lags_sorted[0],
            'max': lags_sorted[-1],
            'avg': sum(lags_sorted) / float(len(lags_sorted)),
        },
        'source_seq': {
            'min': seq_sorted[0],
            'max': seq_sorted[-1],
            'monotonic': seq_values == sorted(seq_values),
        },
        'log_pos': {
            'max': max(log_positions) if log_positions else None,
        },
    }
    if binlog_counts:
        metrics['binlog'] = {
            'files': binlog_counts,
        }
    return metrics
