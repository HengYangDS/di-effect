"""Multi-source fusion helpers.

Responsibility: Align and merge datasets from multiple sources.
Usage: Use when composing fused datasets in pipeline specs.
Boundary: Does not perform ingestion or storage.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_core.normalize.numbers import normalize_int
from di_effect_data.cdc.events import normalize_cdc_events

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_multi_source_cdc_payload',
    'build_fused_cdc_payload',
    'merge_latest_rows',
]

# ============================================================================
# Public API
# ============================================================================


def build_fused_cdc_payload(
    sources: Mapping[str, Iterable[Mapping[str, object]]],
    *,
    key_field: str = 'id',
    ts_field: str = 'updated_at',
    source_field: str = 'source',
    after_fields: Optional[Sequence[str]] = None,
) -> Dict[str, object]:
    """Build a fused CDC payload from an arbitrary number of sources.

    Args:
        sources (Mapping[str, Iterable[Mapping[str, object]]]): Source name to row iterable mapping.
        key_field (str): Field containing the primary key.
        ts_field (str): Field containing the timestamp.
        source_field (str): Field containing the source identifier.
        after_fields (Optional[Sequence[str]]): Fields to include in 'after' payload.

    Returns:
        Dict[str, object]: Fused CDC payload.
    """
    all_rows = []
    source_counts = {}
    for name, rows in sources.items():
        rows_list = list(rows)
        source_counts[name] = len(rows_list)
        # Ensure source field is set correctly
        for row in rows_list:
            row_dict = dict(row)
            row_dict[source_field] = name
            all_rows.append(row_dict)

    events: List[Event] = []
    seq_by_pk: Dict[str, int] = {}
    sources_by_pk: Dict[str, set] = {}
    latest_source: Dict[str, str] = {}

    combined_sorted = sorted(all_rows, key=lambda item: normalize_int(item[ts_field]))
    excluded_fields = {source_field, ts_field}

    for row in combined_sorted:
        pk = str(row[key_field])
        src = str(row[source_field])
        sources_by_pk.setdefault(pk, set()).add(src)
        seq_by_pk[pk] = seq_by_pk.get(pk, 0) + 1
        latest_source[pk] = src
        ts_value = normalize_int(row[ts_field])

        if after_fields is None:
            after = {k: v for k, v in row.items() if k not in excluded_fields}
        else:
            after = {k: row.get(k) for k in after_fields if k in row}
            if key_field in row and key_field not in after:
                after[key_field] = row[key_field]

        events.append(
            {
                'pk': pk,
                'op': 'u',  # Default to update for fusion
                'source_ts': _to_ts(ts_value),
                'source_seq': seq_by_pk[pk],
                'ingest_ts': _to_ts(ts_value + 1),
                'payload': after,
            }
        )

    overlap_keys = sum(1 for s in sources_by_pk.values() if len(s) > 1)
    latest_source_summary = dict.fromkeys(sources, 0)
    for src in latest_source.values():
        if src in latest_source_summary:
            latest_source_summary[src] += 1

    metrics = {
        'input_counts': source_counts,
        'unique_keys': len(sources_by_pk),
        'overlap_keys': overlap_keys,
        'events_total': len(events),
        'latest_source': latest_source_summary,
    }

    return {'events': normalize_cdc_events(events), 'metrics': metrics}


def merge_latest_rows(
    *sources: Iterable[Mapping[str, object]],
    key_field: str,
    ts_field: str,
) -> List[Mapping[str, object]]:
    """Merge rows keeping the latest by timestamp per key.

    Args:
        *sources (Iterable[Mapping[str, object]]): Row iterables to merge.
        key_field (str): Field containing the primary key.
        ts_field (str): Field containing the timestamp.

    Returns:
        List[Mapping[str, object]]: Latest rows per key.
    """
    merged: Dict[str, Mapping[str, object]] = {}
    for row in [item for source in sources for item in list(source)]:
        key = str(row[key_field])
        ts_value = normalize_int(row[ts_field])
        existing = merged.get(key)
        if existing is None or ts_value >= normalize_int(existing[ts_field]):
            merged[key] = row
    return list(merged.values())


def build_multi_source_cdc_payload(
    rdbms_rows: Iterable[Mapping[str, object]],
    csv_rows: Iterable[Mapping[str, object]],
    *,
    key_field: str = 'order_id',
    ts_field: str = 'updated_at',
    source_field: str = 'source',
    after_fields: Optional[Sequence[str]] = None,
) -> Dict[str, object]:
    """Build a CDC payload from multiple source rows.

    Args:
        rdbms_rows (Iterable[Mapping[str, object]]): Rows from the RDBMS source.
        csv_rows (Iterable[Mapping[str, object]]): Rows from the CSV source.
        key_field (str): Field containing the primary key.
        ts_field (str): Field containing the timestamp.
        source_field (str): Field containing the source identifier.
        after_fields (Optional[Sequence[str]]): Optional list of fields to include in the `after` payload.

    Returns:
        Dict[str, object]: CDC payload with normalized events and metrics.
    """
    rdbms_list = list(rdbms_rows)
    csv_list = list(csv_rows)
    events: List[Event] = []
    seq_by_pk: Dict[str, int] = {}
    sources_by_pk: Dict[str, set] = {}
    latest_source: Dict[str, str] = {}

    combined = rdbms_list + csv_list
    combined_sorted = sorted(combined, key=lambda item: normalize_int(item[ts_field]))
    excluded_fields = {source_field, ts_field}
    for row in combined_sorted:
        pk = str(row[key_field])
        source = str(row[source_field])
        sources_by_pk.setdefault(pk, set()).add(source)
        seq_by_pk[pk] = seq_by_pk.get(pk, 0) + 1
        latest_source[pk] = source
        ts_value = normalize_int(row[ts_field])
        if after_fields is None:
            after = {key: row[key] for key in row if key not in excluded_fields}
        else:
            after = {key: row.get(key) for key in after_fields if key in row}
            if key_field in row and key_field not in after:
                after[key_field] = row[key_field]
        events.append(
            {
                'pk': pk,
                'op': 'c' if source == 'rdbms' and seq_by_pk[pk] == 1 else 'u',
                'source_ts': _to_ts(ts_value),
                'source_seq': seq_by_pk[pk],
                'ingest_ts': _to_ts(ts_value + 1),
                'payload': after,
            }
        )

    overlap_keys = sum(1 for sources in sources_by_pk.values() if len(sources) > 1)
    latest_source_counts = {'rdbms': 0, 'csv': 0}
    for source in latest_source.values():
        if source in latest_source_counts:
            latest_source_counts[source] += 1
    metrics = {
        'input_counts': {'rdbms': len(rdbms_list), 'csv': len(csv_list)},
        'unique_keys': len(sources_by_pk),
        'overlap_keys': overlap_keys,
        'events_total': len(events),
        'latest_source': latest_source_counts,
    }
    normalized_events = normalize_cdc_events(events)
    return {'events': normalized_events, 'metrics': metrics}


# ============================================================================
# Private Helpers
# ============================================================================


def _to_ts(value: int) -> str:
    """Convert an integer timestamp token to an ISO string.

    Args:
        value (int): Integer timestamp token.

    Returns:
        str: ISO timestamp string.
    """
    hour = value // 60
    minute = value % 60
    return f'2026-01-01T{hour:02d}:{minute:02d}:00'


# ============================================================================
# Module State
# ============================================================================

Row = Dict[str, object]
Event = Dict[str, object]
