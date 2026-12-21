"""CDC checkpoint helpers.

Responsibility: Build checkpoint and watermark payloads from CDC events.
Usage: Use to persist CDC progress metadata.
Boundary: Does not store checkpoints or emit metrics.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping

from di_effect_data.cdc.events.normalize import checkpoint_sort_key
from di_effect_data.cdc.events.normalize import normalize_cdc_events
from di_effect_data.cdc.events.timestamps import require_ingest_ts
from di_effect_data.cdc.events.timestamps import require_source_ts

# ============================================================================
# Public API
# ============================================================================


def build_checkpoint(
    events: Iterable[Mapping[str, object]],
    *,
    table: str = "orders",
) -> dict[str, object]:
    """Build a CDC checkpoint payload from events."""
    ordered = sorted(normalize_cdc_events(events), key=checkpoint_sort_key)
    if not ordered:
        return {}
    last = ordered[-1]
    checkpoint = {
        "table": table,
        "last_ingest_ts": require_ingest_ts(last),
        "last_source_ts": require_source_ts(last),
        "last_source_seq": last.get("source_seq"),
    }
    extra_fields = {
        "binlog_file": "last_binlog_file",
        "gtid": "last_gtid",
        "log_pos": "last_log_pos",
        "server_id": "last_server_id",
    }
    for src_key, dst_key in extra_fields.items():
        if src_key in last:
            checkpoint[dst_key] = last.get(src_key)
    checkpoint["last_hash"] = last.get("hash")
    return checkpoint


def build_watermark(
    events: Iterable[Mapping[str, object]],
    *,
    job: str = "cdc",
    table_name: str = "orders",
    updated_at: str | None = None,
) -> dict[str, object]:
    """Build a CDC watermark payload from events."""
    ordered = sorted(normalize_cdc_events(events), key=checkpoint_sort_key)
    if not ordered:
        return {}
    last = ordered[-1]
    event_time = require_source_ts(last)
    if updated_at is None:
        updated_at = require_ingest_ts(last)
    return {
        "job": str(job),
        "table_name": str(table_name),
        "event_time": event_time,
        "updated_at": updated_at,
    }
