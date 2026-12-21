"""CDC metrics helpers.

Responsibility: Compute lag and volume metrics from CDC event streams.
Usage: Use to derive monitoring payloads from CDC events.
Boundary: Does not emit metrics or store checkpoints.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping

from di_effect_core.normalize.numbers import normalize_int
from di_effect_data.cdc.events.normalize import normalize_cdc_events
from di_effect_data.cdc.events.normalize import parse_ts
from di_effect_data.cdc.events.timestamps import require_ingest_ts
from di_effect_data.cdc.events.timestamps import require_source_ts

# ============================================================================
# Public API
# ============================================================================


def compute_cdc_metrics(events: Iterable[Mapping[str, object]]) -> dict[str, object]:
    """Compute CDC lag and volume metrics."""
    normalized = normalize_cdc_events(events)
    if not normalized:
        return {}
    op_counts: dict[str, int] = {"c": 0, "u": 0, "d": 0}
    binlog_counts: dict[str, int] = {}
    table_counts: dict[str, int] = {}
    lags: list[int] = []
    seq_values: list[int] = []
    log_positions: list[int] = []
    for event in normalized:
        op = str(event.get("op"))
        op_counts[op] = op_counts.get(op, 0) + 1
        table = event.get("table")
        if table:
            key = str(table)
            table_counts[key] = table_counts.get(key, 0) + 1
        binlog_file = event.get("binlog_file")
        if binlog_file:
            key = str(binlog_file)
            binlog_counts[key] = binlog_counts.get(key, 0) + 1
        source_ts = require_source_ts(event)
        ingest_ts = require_ingest_ts(event)
        lags.append(int((parse_ts(ingest_ts) - parse_ts(source_ts)).total_seconds()))
        seq_values.append(normalize_int(event.get("source_seq", 0)))
        log_pos = event.get("log_pos")
        if isinstance(log_pos, int):
            log_positions.append(log_pos)
    lags_sorted = sorted(lags)
    seq_sorted = sorted(seq_values)
    metrics: dict[str, object] = {
        "events_total": len(normalized),
        "ops": op_counts,
        "tables": table_counts,
        "lag_seconds": {
            "min": lags_sorted[0],
            "max": lags_sorted[-1],
            "avg": sum(lags_sorted) / float(len(lags_sorted)),
        },
        "source_seq": {
            "min": seq_sorted[0],
            "max": seq_sorted[-1],
            "monotonic": seq_values == sorted(seq_values),
        },
        "log_pos": {
            "max": max(log_positions) if log_positions else None,
        },
    }
    if binlog_counts:
        metrics["binlog"] = {
            "files": binlog_counts,
        }
    return metrics
