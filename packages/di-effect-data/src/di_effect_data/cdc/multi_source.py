"""Multi-source fusion helpers.

Responsibility: Align and merge datasets from multiple sources under a declared source priority.
Usage: Use when composing fused datasets in pipeline specs.
Boundary: Does not perform ingestion or storage.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence
from datetime import UTC
from datetime import datetime
from datetime import timedelta

from di_effect_core.normalize.numbers import normalize_int
from di_effect_data.cdc.events.normalize import normalize_cdc_events

# ============================================================================
# Types and Constants
# ============================================================================

_Event = dict[str, object]

# ============================================================================
# Public API
# ============================================================================


def build_fused_cdc_payload(
    sources: Mapping[str, Iterable[Mapping[str, object]]],
    *,
    ingest_ts: str | None = None,
    key_field: str = "id",
    ts_field: str = "updated_at",
    source_field: str = "source",
    after_fields: Sequence[str] | None = None,
) -> dict[str, object]:
    """Build a fused CDC payload from an arbitrary number of sources.

    The mapping order is the declared source priority: the first source wins an equal timestamp.
    ``ingest_ts`` is the arrival time the platform read the sources; nothing is derived from
    ``ts_field``.
    """
    ingest = _require_ingest_ts(ingest_ts)
    pairs: list[tuple[str, Mapping[str, object]]] = []
    source_counts: dict[str, int] = {}
    for name, rows in sources.items():
        rows_list = list(rows)
        source_counts[name] = len(rows_list)
        for row in rows_list:
            row_dict = dict(row)
            row_dict[source_field] = name
            pairs.append((name, row_dict))

    return _fuse_cdc_rows(
        pairs,
        source_counts,
        key_field=key_field,
        ts_field=ts_field,
        source_field=source_field,
        after_fields=after_fields,
        create_source=None,
        ingest_ts=ingest,
    )


def merge_latest_rows(
    *sources: Iterable[Mapping[str, object]],
    key_field: str,
    ts_field: str,
) -> list[Mapping[str, object]]:
    """Merge rows keeping the latest by timestamp per key.

    An equal timestamp keeps the first declared source and its first row, so the result does not
    depend on arrival order.
    """
    merged: dict[str, Mapping[str, object]] = {}
    for row in [item for source in sources for item in list(source)]:
        key = str(row[key_field])
        ts_value = normalize_int(row[ts_field])
        existing = merged.get(key)
        if existing is None or ts_value > normalize_int(existing[ts_field]):
            merged[key] = row
    return list(merged.values())


def build_multi_source_cdc_payload(
    rdbms_rows: Iterable[Mapping[str, object]],
    csv_rows: Iterable[Mapping[str, object]],
    *,
    ingest_ts: str | None = None,
    key_field: str = "order_id",
    ts_field: str = "updated_at",
    source_field: str = "source",
    after_fields: Sequence[str] | None = None,
) -> dict[str, object]:
    """Build a CDC payload from multiple source rows.

    ``rdbms_rows`` is the declared primary source and wins an equal timestamp over ``csv_rows``,
    whatever the rows' ``source`` label says.
    """
    ingest = _require_ingest_ts(ingest_ts)
    rdbms_list = list(rdbms_rows)
    csv_list = list(csv_rows)
    pairs = [("rdbms", row) for row in rdbms_list] + [("csv", row) for row in csv_list]
    return _fuse_cdc_rows(
        pairs,
        {"rdbms": len(rdbms_list), "csv": len(csv_list)},
        key_field=key_field,
        ts_field=ts_field,
        source_field=source_field,
        after_fields=after_fields,
        create_source="rdbms",
        ingest_ts=ingest,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _require_ingest_ts(value: object) -> str:
    if not value:
        raise ValueError("cdc fusion missing ingest_ts")
    return str(value)


def _fuse_cdc_rows(
    pairs: Iterable[tuple[str, Mapping[str, object]]],
    source_counts: Mapping[str, int],
    *,
    key_field: str,
    ts_field: str,
    source_field: str,
    after_fields: Sequence[str] | None,
    create_source: str | None,
    ingest_ts: str,
) -> dict[str, object]:
    """Normalize chronological rows once under the selected source semantics."""
    events: list[_Event] = []
    seq_by_pk: dict[str, int] = {}
    sources_by_pk: dict[str, set[str]] = {}
    latest_source: dict[str, str] = {}
    latest_rank: dict[str, tuple[int, int]] = {}
    priorities = {name: len(source_counts) - index for index, name in enumerate(source_counts)}

    combined_sorted = sorted(pairs, key=lambda item: normalize_int(item[1][ts_field]))
    excluded_fields = {source_field, ts_field}
    for origin, row in combined_sorted:
        pk = str(row[key_field])
        priority = priorities.get(origin, 0)
        sources_by_pk.setdefault(pk, set()).add(origin)
        seq_by_pk[pk] = seq_by_pk.get(pk, 0) + 1
        ts_value = normalize_int(row[ts_field])
        rank = (ts_value, priority)
        if pk not in latest_rank or rank >= latest_rank[pk]:
            latest_rank[pk] = rank
            latest_source[pk] = origin
        if after_fields is None:
            after = {key: row[key] for key in row if key not in excluded_fields}
        else:
            after = {key: row.get(key) for key in after_fields if key in row}
            if key_field in row and key_field not in after:
                after[key_field] = row[key_field]
        events.append(
            {
                "pk": pk,
                "op": "c" if origin == create_source and seq_by_pk[pk] == 1 else "u",
                "source_ts": _to_ts(ts_value),
                "source_seq": seq_by_pk[pk],
                "ingest_ts": ingest_ts,
                "source_priority": priority,
                "payload": after,
            }
        )

    overlap_keys = sum(1 for sources in sources_by_pk.values() if len(sources) > 1)
    latest_source_counts = dict.fromkeys(source_counts, 0)
    for source in latest_source.values():
        if source in latest_source_counts:
            latest_source_counts[source] += 1
    metrics = {
        "input_counts": dict(source_counts),
        "unique_keys": len(sources_by_pk),
        "overlap_keys": overlap_keys,
        "events_total": len(events),
        "latest_source": latest_source_counts,
    }
    normalized_events = normalize_cdc_events(events)
    return {"events": normalized_events, "metrics": metrics}


def _to_ts(value: int) -> str:
    """Convert an integer minute token to an ISO string."""
    moment = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(minutes=value)
    return moment.strftime("%Y-%m-%dT%H:%M:%S")
