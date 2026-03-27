"""CDC checkpoint helpers.

Responsibility: Build checkpoint and watermark payloads from CDC events.
Usage: Use to persist CDC progress metadata.
Boundary: Does not store checkpoints or emit metrics.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Optional

from di_effect_data.cdc._shared import _require_source_ts
from di_effect_data.cdc.events import checkpoint_sort_key
from di_effect_data.cdc.events import normalize_cdc_events

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_checkpoint',
    'build_watermark',
]

# ============================================================================
# Public API
# ============================================================================


def build_checkpoint(
    events: Iterable[Mapping[str, object]],
    *,
    table: str = 'orders',
) -> Dict[str, object]:
    """Build a CDC checkpoint payload from events.

    Args:
        events (Iterable[Mapping[str, object]]): Iterable of CDC event mappings.
        table (str): Table name for the checkpoint.

    Returns:
        Dict[str, object]: Checkpoint mapping or empty dict if no events.
    """
    ordered = sorted(normalize_cdc_events(events), key=checkpoint_sort_key)
    if not ordered:
        return {}
    last = ordered[-1]
    checkpoint = {
        'table': table,
        'last_ingest_ts': last.get('ingest_ts'),
        'last_source_ts': _require_source_ts(last),
        'last_source_seq': last.get('source_seq'),
    }
    extra_fields = {
        'binlog_file': 'last_binlog_file',
        'gtid': 'last_gtid',
        'log_pos': 'last_log_pos',
        'server_id': 'last_server_id',
    }
    for src_key, dst_key in extra_fields.items():
        if src_key in last:
            checkpoint[dst_key] = last.get(src_key)
    checkpoint['last_hash'] = last.get('hash')
    return checkpoint


def build_watermark(
    events: Iterable[Mapping[str, object]],
    *,
    job: str = 'cdc',
    table_name: str = 'orders',
    updated_at: Optional[str] = None,
) -> Dict[str, object]:
    """Build a CDC watermark payload from events.

    Args:
        events (Iterable[Mapping[str, object]]): Iterable of CDC event mappings.
        job (str): Job name for the watermark.
        table_name (str): Table name for the watermark.
        updated_at (Optional[str]): Optional updated_at timestamp override.

    Returns:
        Dict[str, object]: Watermark mapping or empty dict if no events.
    """
    ordered = sorted(normalize_cdc_events(events), key=checkpoint_sort_key)
    if not ordered:
        return {}
    last = ordered[-1]
    event_time = _require_source_ts(last)
    if updated_at is None:
        updated_at = str(last.get('ingest_ts') or event_time)
    return {
        'job': str(job),
        'table_name': str(table_name),
        'event_time': event_time,
        'updated_at': updated_at,
    }
